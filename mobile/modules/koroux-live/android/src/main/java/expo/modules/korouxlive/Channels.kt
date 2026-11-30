package expo.modules.korouxlive

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.media.AudioAttributes
import android.net.Uri
import android.os.Build

/** KorouX's three notification channels. Sounds live in this module's res/raw, so no extra build plugin is needed. */
object Channels {
  const val SERVICE = "koroux_live"
  const val ORDERS = "orders"
  const val UPDATES = "updates"
  const val COLOR = 0xFFC8EE55.toInt()

  fun soundUri(ctx: Context, name: String): Uri = Uri.parse("android.resource://${ctx.packageName}/raw/$name")

  fun smallIcon(ctx: Context): Int {
    val id = ctx.resources.getIdentifier("kx_notification_icon", "drawable", ctx.packageName)
    return if (id != 0) id else ctx.applicationInfo.icon
  }

  fun create(ctx: Context) {
    if (Build.VERSION.SDK_INT < 26) return
    val nm = ctx.getSystemService(NotificationManager::class.java) ?: return
    val attrs = AudioAttributes.Builder()
      .setUsage(AudioAttributes.USAGE_NOTIFICATION)
      .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
      .build()
    nm.createNotificationChannel(NotificationChannel(ORDERS, "New orders", NotificationManager.IMPORTANCE_HIGH).apply {
      description = "New orders and fills: act on these"
      setSound(soundUri(ctx, "koroux_order"), attrs)
      enableVibration(true); vibrationPattern = longArrayOf(0, 90, 60, 90, 60, 260)
      enableLights(true); lightColor = COLOR
      lockscreenVisibility = Notification.VISIBILITY_PUBLIC
    })
    nm.createNotificationChannel(NotificationChannel(UPDATES, "Trade updates", NotificationManager.IMPORTANCE_HIGH).apply {
      description = "Stop moves and closed trades"
      setSound(soundUri(ctx, "koroux_update"), attrs)
      enableVibration(true); vibrationPattern = longArrayOf(0, 70)
      lockscreenVisibility = Notification.VISIBILITY_PUBLIC
    })
    nm.createNotificationChannel(NotificationChannel(SERVICE, "Live connection", NotificationManager.IMPORTANCE_MIN).apply {
      description = "Shows that KorouX is connected and watching the markets"
      setSound(null, null); setShowBadge(false)
    })
  }
}
