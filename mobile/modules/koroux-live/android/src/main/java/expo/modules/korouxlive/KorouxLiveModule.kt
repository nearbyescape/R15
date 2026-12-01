package expo.modules.korouxlive

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.PowerManager
import android.provider.Settings
import androidx.core.app.NotificationManagerCompat
import expo.modules.kotlin.exception.Exceptions
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition

class KorouxLiveModule : Module() {
  private val context: Context
    get() = appContext.reactContext ?: throw Exceptions.ReactContextLost()

  override fun definition() = ModuleDefinition {
    Name("KorouxLive")

    /** Turns live alerts on for this server and session token, and (re)starts the service. */
    Function("start") { baseUrl: String, token: String ->
      val prefs = Prefs(context)
      if (prefs.token != token || prefs.baseUrl != baseUrl) {
        prefs.baseUrl = baseUrl
        prefs.token = token
      }
      prefs.enabled = true
      prefs.paused = false
      LiveService.start(context)
      KeepAlive.schedule(context)
      true
    }

    Function("stop") {
      Prefs(context).apply { enabled = false; paused = false; token = null }
      KeepAlive.cancel(context)
      LiveService.stop(context)
    }

    /** Creates the New orders / Trade updates channels (with KorouX sounds). Safe to call repeatedly. */
    Function("ensureChannels") { Channels.create(context) }

    /** Whether the user allows KorouX notifications (the runtime permission on Android 13+, or the app switch). */
    Function("notificationsAllowed") { NotificationManagerCompat.from(context).areNotificationsEnabled() }

    /** Opens KorouX's notification settings (for when the permission was denied permanently). */
    Function("openNotificationSettings") {
      val intent = Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS)
        .putExtra(Settings.EXTRA_APP_PACKAGE, context.packageName)
        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
      runCatching { context.startActivity(intent) }.onFailure {
        context.startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:${context.packageName}"))
          .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
      }
    }

    /** Plays "koroux_order" or "koroux_update" on the notification stream. */
    Function("playSound") { name: String -> Channels.play(context, if (name == "update") "koroux_update" else "koroux_order") }

    /** The native crash recorded on a previous run, if any (returned once). */
    Function("takeLastCrash") { CrashRecorder.take(context) }

    Function("isRunning") { LiveService.running }
    Function("isEnabled") { Prefs(context).enabled }
    Function("setAppVisible") { visible: Boolean -> LiveService.setAppVisible(visible) }
    Function("isPaused") { Prefs(context).paused }

    /** Health of the alert link, for the app's status line. Times are epoch milliseconds (0 = never). */
    Function("status") {
      val p = Prefs(context)
      mapOf("enabled" to p.enabled, "paused" to p.paused, "running" to LiveService.running,
            "lastConnected" to p.lastConnected, "lastMessage" to p.lastMessage, "lastAlert" to p.lastAlert,
            "lastId" to p.lastId)
    }

    Function("isIgnoringBatteryOptimizations") {
      val pm = context.getSystemService(Context.POWER_SERVICE) as PowerManager
      pm.isIgnoringBatteryOptimizations(context.packageName)
    }

    /** Opens the system dialog that exempts KorouX from battery optimisation (needed for reliable alerts). */
    Function("requestIgnoreBatteryOptimizations") {
      val intent = Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:${context.packageName}"))
        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
      runCatching { context.startActivity(intent) }.onFailure {
        context.startActivity(Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
      }
    }
  }
}
