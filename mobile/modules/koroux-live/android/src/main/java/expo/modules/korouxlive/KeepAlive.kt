package expo.modules.korouxlive

import android.app.AlarmManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.os.SystemClock

/**
 * A check every 15 minutes that also runs while the phone sleeps (Doze): it wakes the service, verifies the
 * connection with a ping (reconnecting if it died silently overnight) and fetches any signal it missed.
 * Inexact "allow while idle" alarms need no special permission.
 */
object KeepAlive {
  private const val EVERY_MS = 15 * 60 * 1000L

  private fun intent(ctx: Context) = PendingIntent.getBroadcast(
    ctx, 7, Intent(ctx, KeepAliveReceiver::class.java), PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)

  fun schedule(ctx: Context) {
    val am = ctx.getSystemService(AlarmManager::class.java) ?: return
    runCatching { am.setAndAllowWhileIdle(AlarmManager.ELAPSED_REALTIME_WAKEUP, SystemClock.elapsedRealtime() + EVERY_MS, intent(ctx)) }
  }

  fun cancel(ctx: Context) {
    ctx.getSystemService(AlarmManager::class.java)?.cancel(intent(ctx))
  }
}

class KeepAliveReceiver : BroadcastReceiver() {
  override fun onReceive(context: Context, intent: Intent) {
    val prefs = Prefs(context)
    if (!prefs.enabled || prefs.token.isNullOrEmpty()) return
    val svc = LiveService.instance
    if (svc != null) svc.keepAlive() else runCatching { LiveService.start(context) }   // restarted if it was killed
    KeepAlive.schedule(context)
  }
}
