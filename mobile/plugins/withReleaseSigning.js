// Signs release builds with your own upload key when these Gradle properties (or ORG_GRADLE_PROJECT_* env vars)
// are set: KX_UPLOAD_STORE_FILE, KX_UPLOAD_STORE_PASSWORD, KX_UPLOAD_KEY_ALIAS, KX_UPLOAD_KEY_PASSWORD.
// Without them, release builds use the debug key (fine for testing, not for distribution).
const { withAppBuildGradle } = require("expo/config-plugins");

const MARK = "// koroux-release-signing";
const BLOCK = `
${MARK}
android {
    signingConfigs {
        release {
            if (project.hasProperty('KX_UPLOAD_STORE_FILE')) {
                storeFile file(KX_UPLOAD_STORE_FILE)
                storePassword KX_UPLOAD_STORE_PASSWORD
                keyAlias KX_UPLOAD_KEY_ALIAS
                keyPassword KX_UPLOAD_KEY_PASSWORD
            }
        }
    }
    buildTypes {
        release {
            if (project.hasProperty('KX_UPLOAD_STORE_FILE')) {
                signingConfig signingConfigs.release
            }
        }
    }
}
`;

module.exports = (config) =>
  withAppBuildGradle(config, (cfg) => {
    if (!cfg.modResults.contents.includes(MARK)) cfg.modResults.contents += BLOCK;
    return cfg;
  });
