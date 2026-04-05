import os
import unittest
from unittest import mock


class RuntimeConfigTests(unittest.TestCase):
    def test_qt_plugin_paths_are_derived_from_pyqt6(self):
        from frontend.desktop_pet import runtime

        plugins_path, platforms_path = runtime.qt_plugin_paths()

        self.assertTrue(plugins_path.endswith("Qt6/plugins"))
        self.assertEqual(os.path.join(plugins_path, "platforms"), platforms_path)

    def test_configure_qt_plugin_paths_sets_environment(self):
        from frontend.desktop_pet import runtime

        with mock.patch.dict(os.environ, {}, clear=False):
            plugins_path, platforms_path = runtime.configure_qt_plugin_paths()

            self.assertEqual(os.environ["QT_PLUGIN_PATH"], plugins_path)
            self.assertEqual(
                os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"],
                platforms_path,
            )


if __name__ == "__main__":
    unittest.main()
