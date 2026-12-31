from pipeline import *
from tempfile import TemporaryDirectory
import unittest

class Workflow(unittest.TestCase):
    def test_workflow(self):
        # Only use a fresh, disposable database for this test.
        db=connect(None if os.getenv('TEST_POSTGRES') else ':memory:')
        self.assertEqual(sync(db,SAMPLE)['inserted'],12)
        self.assertEqual(sync(db,SAMPLE)['unchanged'],12)
        before=queue(db)
        self.assertEqual(sum(r['due'] for r in before),4)
        self.assertEqual(sum(bool(r['issues']) for r in before),5)
        self.assertEqual({r['referral_id'] for r in before if r['possible_duplicate']},{'REF005','REF006'})
        log_contact(db,'REF003','Staff_C','Requested document',date(2026,10,15))
        self.assertEqual(sync(db,UPDATE),dict(inserted=1,updated=3,unchanged=0,stale=0))
        self.assertEqual(sync(db,SAMPLE)['stale'],3)
        self.assertEqual(sync(db,UPDATE)['unchanged'],4)
        after=queue(db)
        self.assertEqual(len(after),13)
        r=next(r for r in after if r['referral_id']=='REF003')
        self.assertEqual((r['note'],r['due'],r['issues']),('Requested document',False,''))
        self.assertEqual(run(db,'SELECT COUNT(*) FROM source_history').fetchone()[0],16)
        with TemporaryDirectory() as temp:
            path=Path(temp)/'bad.csv'
            lines=SAMPLE.read_text().splitlines()
            path.write_text('\n'.join([lines[0],lines[1].replace('REF001','REF099'),lines[2].replace('Scheduled','Pending')]))
            with self.assertRaises(ValueError):
                sync(db,path)
            self.assertEqual(queue(db),after)
        db.close()

if __name__=='__main__': unittest.main()
