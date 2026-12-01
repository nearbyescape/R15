package expo.modules.korouxlive

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

/** Restarts live alerts after a reboot or an app update, if the user had them on. */
class BootReceiver : BroadcastReceiver() {
  override fun onReceive(context: Context, intent: Intent) {
    val action = intent.action ?: return
    if (action != Intent.ACTION_BOOT_COMPLETED && action != Intent.ACTION_MY_PACKAGE_REPLACED) return
    val prefs = Prefs(context)
    if (prefs.enabled && !prefs.token.isNullOrEmpty()) {
      runCatching { LiveService.start(context) }
      KeepAlive.schedule(context)
    }
  }
}
