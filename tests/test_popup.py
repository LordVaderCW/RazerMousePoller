import unittest

from razer_mouse_poller.windows import popup_position


class PopupPlacementTests(unittest.TestCase):
    def test_bottom_right_stays_above_taskbar(self):
        x, y, direction = popup_position(300, 180, (0, 0, 1920, 1040))
        self.assertEqual((x, y, direction), (1612, 852, 1))

    def test_top_taskbar_still_uses_bottom_right(self):
        x, y, direction = popup_position(300, 180, (0, 40, 1920, 1080))
        self.assertEqual((x, y, direction), (1612, 892, 1))

    def test_secondary_monitor_left_of_primary(self):
        x, y, direction = popup_position(300, 180, (-1920, 0, 0, 1040))
        self.assertEqual((x, y, direction), (-308, 852, 1))

    def test_vertical_taskbar_at_left(self):
        x, y, _ = popup_position(200, 234, (40, 0, 1920, 1080))
        self.assertGreaterEqual(x, 48)
        self.assertLessEqual(y + 234, 1072)

    def test_scaled_popup_fits_work_area(self):
        x, y, _ = popup_position(600, 360, (1920, 0, 3840, 2080), 16)
        self.assertEqual((x, y), (3224, 1704))


if __name__ == "__main__":
    unittest.main()
