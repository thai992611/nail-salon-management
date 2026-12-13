import unittest,tempfile
from pathlib import Path
import app
class BookingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=app.DB; app.DB=Path(self.tmp.name)/'test.db'; app.init(False)
        self.b=dict(customer='Test',staff_id=1,day='2027-02-01',start='10:00',duration=60,service='Color',price=4480,status='予約済')
    def tearDown(self): app.DB=self.old; self.tmp.cleanup()
    def test_create(self): self.assertGreater(app.save(self.b),0); self.assertEqual(len(app.list_bookings('2027-02')),1)
    def test_overlap(self):
        app.save(self.b)
        with self.assertRaises(ValueError): app.save(dict(self.b,start='10:30'))
    def test_adjacent(self): app.save(self.b); app.save(dict(self.b,start='11:00')); self.assertEqual(len(app.list_bookings('2027-02')),2)
    def test_other_staff(self): app.save(self.b); app.save(dict(self.b,staff_id=2)); self.assertEqual(len(app.list_bookings('2027-02')),2)
    def test_cancel_releases_slot(self):
        i=app.save(self.b); app.save(dict(self.b,status='キャンセル'),i); app.save(self.b); self.assertEqual(app.metrics('2027-02')['bookings'],1)
    def test_revenue(self):
        i=app.save(self.b); self.assertEqual(app.metrics('2027-02')['revenue'],0); app.save(dict(self.b,status='完了'),i); self.assertEqual(app.metrics('2027-02')['revenue'],4480)
    def test_outside_hours(self):
        with self.assertRaises(ValueError): app.save(dict(self.b,start='22:30'))
    def test_invalid_price(self):
        with self.assertRaises(ValueError): app.save(dict(self.b,price=-1))
    def test_filter(self): app.save(self.b); self.assertEqual(len(app.list_bookings('2027-02',staff=2)),0)
    def test_update_missing(self):
        with self.assertRaises(LookupError): app.save(self.b,999)
if __name__=='__main__': unittest.main()
