package expo.modules.korouxlive

import android.content.Context

/** Service settings in app-private storage (readable only by the KorouX app). */
class Prefs(ctx: Context) {
  private val p = ctx.getSharedPreferences("koroux_live", Context.MODE_PRIVATE)

  var enabled: Boolean
    get() = p.getBoolean("enabled", false)
    set(v) { p.edit().putBoolean("enabled", v).apply() }
  var baseUrl: String?
    get() = p.getString("base_url", null)
    set(v) { p.edit().putString("base_url", v).apply() }
  var token: String?
    get() = p.getString("token", null)
    set(v) { p.edit().putString("token", v).apply() }
  var lastId: Long
    get() = p.getLong("last_id", 0L)
    set(v) { p.edit().putLong("last_id", v).apply() }
}
