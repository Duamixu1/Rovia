import unittest


class TelemetryParsingTests(unittest.TestCase):
    def test_parse_hrv_payload_maps_metrics_and_stress(self):
        from frontend.desktop_pet.telemetry import parse_wristband_payload

        payload = '{"bpm":72.3,"rmssd":34.1,"sdnn":20.5,"focus":68}'
        parsed = parse_wristband_payload(payload)

        self.assertEqual(parsed["metrics_status"], "ready")
        self.assertEqual(parsed["hrv"], 34.1)
        self.assertEqual(parsed["bpm"], 72.3)
        self.assertEqual(parsed["sdnn"], 20.5)
        self.assertEqual(parsed["focus"], 68)
        self.assertEqual(parsed["stress_level"], 32)

    def test_parse_warming_up_payload_keeps_metrics_empty(self):
        from frontend.desktop_pet.telemetry import parse_wristband_payload

        parsed = parse_wristband_payload('{"status":"warming_up"}')

        self.assertEqual(parsed["metrics_status"], "warming_up")
        self.assertIsNone(parsed["hrv"])
        self.assertIsNone(parsed["stress_level"])


if __name__ == "__main__":
    unittest.main()
