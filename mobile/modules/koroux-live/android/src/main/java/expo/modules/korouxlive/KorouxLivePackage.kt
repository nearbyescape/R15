package expo.modules.korouxlive

import android.app.Application
import android.content.Context
import android.util.Log
import expo.modules.core.interfaces.ApplicationLifecycleListener
import expo.modules.core.interfaces.Package

/** Registered by Expo autolinking: installs the crash recorder when the app process starts, before any UI. */
class KorouxLivePackage : Package {
  override fun createApplicationLifecycleListeners(context: Context): List<ApplicationLifecycleListener> =
    listOf(object : ApplicationLifecycleListener {
      override fun onCreate(application: Application) = CrashRecorder.install(application)
    })
}

/**
 * A native crash closes the app before JavaScript can show anything. This records the exception and stack
 * (synchronously, it's the last thing the process does) so the app can report it on the next launch.
 */
object CrashRecorder {
  private const val PREFS = "koroux_crash"

  fun install(app: Application) {
    val previous = Thread.getDefaultUncaughtExceptionHandler()
    Thread.setDefaultUncaughtExceptionHandler { thread, e ->
      runCatching {
        app.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
          .putString("crash", "${e.javaClass.name}: ${e.message}\nthread: ${thread.name}\n${Log.getStackTraceString(e).take(6000)}")
          .putLong("at", System.currentTimeMillis())
          .commit()
      }
      previous?.uncaughtException(thread, e)
    }
  }

  fun take(ctx: Context): String? {
    val p = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
    val c = p.getString("crash", null) ?: return null
    p.edit().remove("crash").apply()
    return c
  }
}
