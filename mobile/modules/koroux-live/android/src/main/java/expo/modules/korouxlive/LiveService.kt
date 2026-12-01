package expo.modules.korouxlive

import android.app.Notification
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.net.ConnectivityManager
import android.net.Network
import android.net.Uri
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
import android.os.SystemClock
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat
import androidx.core.content.ContextCompat
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import org.json.JSONArray
import org.json.JSONObject
import java.net.URLEncoder
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

/**
 * Keeps a WebSocket open to the KorouX server (signals-only mode) and posts a notification for every signal,
 * using KorouX's own channels and sounds. No Firebase / Google services: the alert travels phone <-> your server.
 *
 * - Reconnects with exponential back-off (2 s .. 60 s) and immediately when a network becomes available.
 * - After every (re)connect it fetches missed signals (/api/signals?after_id=last), so nothing is lost while
 *   the phone was offline or in deep sleep. Signal ids de-duplicate live vs. catch-up deliveries.
 * - Silent while the app is open (the app plays the sound and shows its own toast). "Open" expires 90 s after
 *   the app's last heartbeat, so a crashed or killed screen can never mute alerts for good.
 * - Every 15 minutes, also in deep sleep, a keep-alive pings the server, reconnects a silently dead link and
 *   fetches missed signals (KeepAlive.kt).
 * - If the server's signal numbering went backwards (its database was recreated), the phone resets its marker
 *   instead of treating every new signal as already shown.
 * - A rejected session (WebSocket close 4401 / HTTP 401) pauses alerts and asks the user to sign in again; they
 *   resume by themselves after the next sign-in.
 */
class LiveService : Service() {

  companion object {
    @Volatile var running = false
    @Volatile var instance: LiveService? = null
    /** elapsedRealtime until which the app counts as open (heartbeat from the app every 30 s). */
    @Volatile var appVisibleUntil = 0L
    fun setAppVisible(visible: Boolean) { appVisibleUntil = if (visible) SystemClock.elapsedRealtime() + 90_000 else 0L }
    private fun appVisible() = SystemClock.elapsedRealtime() < appVisibleUntil

    const val CH_SERVICE = Channels.SERVICE
    const val CH_ORDERS = Channels.ORDERS
    const val CH_UPDATES = Channels.UPDATES
    private const val FG_ID = 4100

    fun start(ctx: Context) = ContextCompat.startForegroundService(ctx, Intent(ctx, LiveService::class.java))
    fun stop(ctx: Context) { ctx.stopService(Intent(ctx, LiveService::class.java)) }
  }

  private val main = Handler(Looper.getMainLooper())
  private val io = Executors.newSingleThreadExecutor()
  private val client = OkHttpClient.Builder()
    .pingInterval(30, TimeUnit.SECONDS)          // keeps NAT/proxy mappings alive and detects dead links
    .readTimeout(0, TimeUnit.MILLISECONDS)
    .connectTimeout(15, TimeUnit.SECONDS)
    .build()
  private var ws: WebSocket? = null
  private var pingSentAt = 0L
  private var backoffMs = 2_000L
  private var stopped = false
  private var netCallback: ConnectivityManager.NetworkCallback? = null
  private lateinit var prefs: Prefs

  override fun onBind(intent: Intent?): IBinder? = null

  override fun onCreate() {
    super.onCreate()
    prefs = Prefs(this)
    Channels.create(this)
    val type = if (Build.VERSION.SDK_INT >= 34) ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE else 0
    ServiceCompat.startForeground(this, FG_ID, statusNotification("Connecting to KorouX…"), type)
    running = true
    instance = this
    KeepAlive.schedule(this)
    val cm = getSystemService(ConnectivityManager::class.java)
    netCallback = object : ConnectivityManager.NetworkCallback() {
      override fun onAvailable(network: Network) { main.post { backoffMs = 2_000L; connect() } }
    }.also { cm?.registerDefaultNetworkCallback(it) }
  }

  override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
    if (!prefs.enabled || prefs.token.isNullOrEmpty() || prefs.baseUrl.isNullOrEmpty()) {
      stopSelf()
      return START_NOT_STICKY
    }
    main.post { connect() }
    return START_STICKY
  }

  override fun onDestroy() {
    stopped = true
    running = false
    if (instance === this) instance = null
    ws?.close(1000, "stopped")
    ws = null
    netCallback?.let { runCatching { getSystemService(ConnectivityManager::class.java)?.unregisterNetworkCallback(it) } }
    main.removeCallbacksAndMessages(null)
    io.shutdownNow()
    super.onDestroy()
  }

  // ------------------------------------------------------------------------------------------- connection
  private fun connect() {
    if (stopped || ws != null) return
    val base = prefs.baseUrl ?: return
    val token = prefs.token ?: return
    val url = base.trimEnd('/').replaceFirst("http", "ws") + "/ws?mode=signals&token=" + URLEncoder.encode(token, "UTF-8")
    ws = client.newWebSocket(Request.Builder().url(url).build(), object : WebSocketListener() {
      override fun onOpen(webSocket: WebSocket, response: Response) {
        main.post {
          backoffMs = 2_000L
          prefs.lastConnected = System.currentTimeMillis()
          prefs.lastMessage = prefs.lastConnected
          updateStatus("Watching BTC · ETH · Gold · Silver")
        }
      }

      override fun onMessage(webSocket: WebSocket, text: String) {
        prefs.lastMessage = System.currentTimeMillis()
        val msg = runCatching { JSONObject(text) }.getOrNull() ?: return
        when (msg.optString("type")) {
          "hello" -> {
            val serverLast = msg.optLong("last_id", 0L)
            // first run: start from now. Numbering went backwards: the server's database is new; follow it.
            if (prefs.lastId == 0L || serverLast < prefs.lastId) prefs.lastId = serverLast
            catchUp()
          }
          "signal" -> msg.optJSONObject("event")?.let { ev -> main.post { handle(ev) } }
        }
      }

      override fun onClosing(webSocket: WebSocket, code: Int, reason: String) { webSocket.close(code, null) }

      override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
        main.post { if (ws === webSocket) { ws = null; if (code == 4401) sessionExpired() else reconnectLater() } }
      }

      override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
        main.post { if (ws === webSocket) { ws = null; if (response?.code == 401) sessionExpired() else reconnectLater() } }
      }
    })
  }

  private fun reconnectLater() {
    if (stopped) return
    updateStatus("Reconnecting…")
    main.postDelayed({ connect() }, backoffMs)
    backoffMs = (backoffMs * 2).coerceAtMost(60_000L)
  }

  /** Called by the 15-minute alarm (also in deep sleep): verify the link with a ping, reconnect it if it died
   *  silently, and fetch anything missed. A short wake lock keeps the CPU up while this completes. */
  fun keepAlive() {
    val wl = getSystemService(PowerManager::class.java)?.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "koroux:keepalive")
    runCatching { wl?.acquire(20_000) }
    main.post {
      val sock = ws
      if (sock == null) {
        backoffMs = 2_000L
        connect()
      } else {
        pingSentAt = System.currentTimeMillis()
        sock.send("ping")                                                  // the server answers {"type":"pong"}
        main.postDelayed({
          if (ws === sock && prefs.lastMessage < pingSentAt) {               // no answer: the link is dead
            sock.cancel(); ws = null; backoffMs = 2_000L; connect()
          }
        }, 10_000)
        catchUp()
      }
    }
  }

  /** Fetch signals newer than the last one shown (after a disconnect, reboot or deep sleep). */
  private fun catchUp() {
    val base = prefs.baseUrl ?: return
    val token = prefs.token ?: return
    io.execute {
      val last = prefs.lastId
      val req = Request.Builder()
        .url("${base.trimEnd('/')}/api/signals?limit=20" + if (last > 0) "&after_id=$last" else "")
        .header("Authorization", "Bearer $token")
        .build()
      runCatching {
        client.newCall(req).execute().use { r ->
          if (r.code == 401) { main.post { sessionExpired() }; return@use }
          if (!r.isSuccessful) return@use
          val arr = JSONArray(r.body?.string() ?: "[]")                        // newest first
          if (last == 0L) {                                                    // first run: remember, don't notify
            prefs.lastId = if (arr.length() > 0) arr.getJSONObject(0).optLong("id", 0L) else 0L
            return@use
          }
          val events = (0 until arr.length()).map { arr.getJSONObject(it) }.reversed()
          main.post { events.forEach { handle(it) } }
        }
      }
    }
  }

  // ------------------------------------------------------------------------------------------- notifications
  /** Lines of each grouped notification (one per market per 4h close for orders, one per close for stops). */
  private val groups = LinkedHashMap<String, MutableList<String>>()

  /**
   * Notifies trade signals only: new orders and stop moves (and test alerts). Fills and closes are confirmations
   * (the exchange stop closes the trade by itself) and stay in the app's feed. Every signal handled, notified or
   * not, is confirmed to the server ("ack:<id>"), so a missed delivery shows up on the admin page.
   */
  private fun handle(ev: JSONObject) {
    val id = ev.optLong("id", 0L)
    if (id > 0) {
      if (id <= prefs.lastId) return                                          // already shown
      prefs.lastId = id
    }
    val type = ev.optString("type")
    if (id > 0) ws?.send("ack:$id")
    if (type != "ORDER" && type != "STOP_MOVE" && type != "TEST") return     // fills / closes: feed only
    if (appVisible()) return                                                  // the open app alerts in-app
    val channel = if (type == "STOP_MOVE") CH_UPDATES else CH_ORDERS
    val asset = ev.optString("asset")
    val cycle = ev.optLong("ts", System.currentTimeMillis())
    val key = when (type) { "ORDER" -> "order:$asset:$cycle"; "STOP_MOVE" -> "stop:$cycle"; else -> "test:$id" }
    val line = when (type) {
      "ORDER" -> ev.optString("title") + (if (ev.has("stop")) " · stop %s".format(fmt(ev.optDouble("stop"))) else "") +
        (if (ev.has("qty")) " · size %.4f · risk %.2f USDT".format(ev.optDouble("qty"), ev.optDouble("risk_usdt", 0.0)) else "")
      "STOP_MOVE" -> ev.optString("title").removePrefix("Move stop · ") + ": new stop " + fmt(ev.optDouble("stop"))
      else -> ev.optString("body")
    }
    val lines = groups.getOrPut(key) { mutableListOf() }.also { it.add(line) }
    while (groups.size > 40) groups.remove(groups.keys.first())
    val title = when {
      type == "STOP_MOVE" -> if (lines.size == 1) "Move stop · " + line.substringBefore(":") else "Move ${lines.size} stops"
      type == "ORDER" && lines.size > 1 -> "${ev.optString("side")} ${name(asset)} · ${lines.size} orders to place"
      else -> ev.optString("title", "KorouX")
    }
    val text = if (lines.size == 1) (if (type == "ORDER") line.substringAfter(" · ", line) else line) else lines.first()
    val style = NotificationCompat.InboxStyle().setBigContentTitle(title)
    lines.forEach { style.addLine(it) }
    val n = NotificationCompat.Builder(this, channel)
      .setSmallIcon(Channels.smallIcon(this))
      .setColor(Channels.COLOR)
      .setContentTitle(title)
      .setContentText(text)
      .setStyle(if (lines.size == 1) NotificationCompat.BigTextStyle().bigText(if (type == "ORDER") ev.optString("body") + "\n" + line else line) else style)
      .setOnlyAlertOnce(true)                                                // one chime per group
      .setAutoCancel(true)
      .setCategory(NotificationCompat.CATEGORY_MESSAGE)
      .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
      .setPriority(if (channel == CH_ORDERS) NotificationCompat.PRIORITY_MAX else NotificationCompat.PRIORITY_HIGH)
      .setContentIntent(openApp())
    if (Build.VERSION.SDK_INT < 26) n.setSound(Channels.soundUri(this, if (channel == CH_ORDERS) "koroux_order" else "koroux_update"))
    getSystemService(NotificationManager::class.java)?.notify(key, 1, n.build())
    prefs.lastAlert = System.currentTimeMillis()
  }

  private fun fmt(v: Double): String = if (v >= 1000) "%,.2f".format(v) else if (v >= 10) "%.2f".format(v) else "%.3f".format(v)
  private fun name(a: String) = when (a) { "BTC" -> "Bitcoin"; "ETH" -> "Ethereum"; "GOLD" -> "Gold"; "SILVER" -> "Silver"; else -> a }

  private fun sessionExpired() {
    prefs.enabled = false
    prefs.paused = true                                   // resumes by itself after the next sign-in
    val n = NotificationCompat.Builder(this, CH_UPDATES)
      .setSmallIcon(Channels.smallIcon(this))
      .setContentTitle("KorouX: please sign in again")
      .setContentText("Your session ended, so live alerts are paused. Open the app and sign in.")
      .setAutoCancel(true)
      .setContentIntent(openApp())
      .build()
    getSystemService(NotificationManager::class.java)?.notify("session", 1, n)
    stopSelf()
  }

  private fun statusNotification(text: String): Notification =
    NotificationCompat.Builder(this, CH_SERVICE)
      .setSmallIcon(Channels.smallIcon(this))
      .setColor(Channels.COLOR)
      .setContentTitle("KorouX live alerts")
      .setContentText(text)
      .setOngoing(true)
      .setSilent(true)
      .setPriority(NotificationCompat.PRIORITY_MIN)
      .setContentIntent(openApp())
      .build()

  private fun updateStatus(text: String) {
    if (!stopped) getSystemService(NotificationManager::class.java)?.notify(FG_ID, statusNotification(text))
  }

  private fun openApp(): PendingIntent {
    val intent = Intent(Intent.ACTION_VIEW, Uri.parse("koroux://signals")).apply {
      setPackage(packageName)
      addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP)
    }
    return PendingIntent.getActivity(this, 0, intent, PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
  }

}
