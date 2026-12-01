package expo.modules.korouxlive

import android.content.Context

/** Service settings and health in app-private storage (readable only by the KorouX app). */
class Prefs(ctx: Context) {
  private val p = ctx.getSharedPreferences("koroux_live", Context.MODE_PRIVATE)

  /** The user turned alerts on (and has not turned them off). */
  var enabled: Boolean
    get() = p.getBoolean("enabled", false)
    set(v) { p.edit().putBoolean("enabled", v).apply() }
  /** Alerts are wanted but paused because the session ended; they resume by themselves after the next sign-in. */
  var paused: Boolean
    get() = p.getBoolean("paused", false)
    set(v) { p.edit().putBoolean("paused", v).apply() }
  var baseUrl: String?
    get() = p.getString("base_url", null)
    set(v) { p.edit().putString("base_url", v).apply() }
  var token: String?
    get() = p.getString("token", null)
    set(v) { p.edit().putString("token", v).apply() }
  var lastId: Long
    get() = p.getLong("last_id", 0L)
    set(v) { p.edit().putLong("last_id", v).apply() }
  // health, shown in the app (epoch ms)
  var lastConnected: Long
    get() = p.getLong("last_connected", 0L)
    set(v) { p.edit().putLong("last_connected", v).apply() }
  var lastMessage: Long
    get() = p.getLong("last_message", 0L)
    set(v) { p.edit().putLong("last_message", v).apply() }
  var lastAlert: Long
    get() = p.getLong("last_alert", 0L)
    set(v) { p.edit().putLong("last_alert", v).apply() }
}
