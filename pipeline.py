"""Synthetic referrals only. All source timestamps are normalized to UTC seconds."""
from pathlib import Path
from datetime import date, datetime, timedelta, timezone
import csv, json, os, sqlite3, uuid, argparse, time

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT/'data/synthetic_referrals_01.csv'
UPDATE = ROOT/'data/updates.csv'
AS_OF = date(2026,10,11)
FIELDS = 'referral_id patient_id clinic_id specialty diagnosis_code created_date status documents_complete updated_at_utc'.split()
CLINICS = ['Clinic_'+x for x in 'ABCD']

def run(db, sql, args=()):
    if not isinstance(db,sqlite3.Connection):
        sql = sql.replace('?', '%s')
    return db.execute(sql,args)

def connect(path=None):
    if path is None and os.getenv('DATABASE_URL'):
        import psycopg
        db = psycopg.connect(os.environ['DATABASE_URL'])
    else:
        db = sqlite3.connect(path or ROOT/'referrals.db',timeout=15)
        db.execute('PRAGMA foreign_keys=ON')
    for stmt in (ROOT/'sql/schema.sql').read_text().split(';'):
        if stmt.strip():
            if 'CREATE VIEW IF NOT EXISTS' in stmt and not isinstance(db,sqlite3.Connection):
                if run(db, "SELECT to_regclass('worklist')").fetchone()[0]:
                    continue
                stmt=stmt.replace('CREATE VIEW IF NOT EXISTS','CREATE VIEW')
            run(db,stmt)
    for clinic in CLINICS:
        run(db,'INSERT INTO clinics VALUES (?) ON CONFLICT DO NOTHING',(clinic,))
    db.commit()
    return db

def parse(row):
    if len(row)!=len(FIELDS):
        raise ValueError('Wrong number of fields')
    r,p,c,s,code,day,status,docs,stamp=[x.strip() for x in row]
    if not r or not s or c not in CLINICS or status not in ('Pending','Scheduled','Completed','Cancelled') or docs not in ('yes','no'):
        raise ValueError('Invalid identifier, specialty, clinic, status or documents')
    dt=datetime.strptime(stamp,'%Y-%m-%dT%H:%M:%SZ')
    if date.fromisoformat(day)>dt.date():
        raise ValueError('Update predates referral')
    return (r,p or None,c,s,code or None,date.fromisoformat(day).isoformat(),status,docs,dt.isoformat()+'Z')

class VersionConflict(ValueError):
    pass


def apply_record(db, record, upsert):
    """Apply one parsed source record. The caller owns the batch transaction."""
    old = run(db, 'SELECT * FROM referrals WHERE referral_id=?', (record[0],)).fetchone()
    if old and old[-1] == record[-1] and old != record:
        raise VersionConflict('conflicting versions at the same time')
    if run(db, upsert, record).rowcount:
        run(db, 'INSERT INTO source_history VALUES (?,?,?)',
            (record[0], record[-1], json.dumps(record)))
        return 'updated' if old else 'inserted'
    return 'unchanged' if old == record else 'stale'


def sync(db,path):
    # Reject malformed batches atomically. Missing clinical fields go to review.
    stats=dict(inserted=0,updated=0,unchanged=0,stale=0)
    upsert=(ROOT/'sql/upsert.sql').read_text()
    try:
        with open(path,encoding='utf-8-sig',newline='') as f:
            rows=csv.reader(f)
            if next(rows,None)!=FIELDS:
                raise ValueError('Unexpected CSV header')
            for n,row in enumerate(rows,2):
                try:
                    record=parse(row)
                except ValueError as exc:
                    raise ValueError(f'Row {n}: {exc}') from exc
                try:
                    stats[apply_record(db, record, upsert)] += 1
                except VersionConflict as exc:
                    raise ValueError(f'Row {n}: {exc}') from exc
        db.commit()
        return stats
    except Exception:
        db.rollback()
        raise

def log_contact(db,ref,actor,note,due):
    if not actor.strip() or not note.strip():
        raise ValueError('Staff alias and action required')
    run(db,'INSERT INTO actions VALUES (?,?,?,?,?,?)',
        (uuid.uuid4().hex,ref,actor.strip(),note.strip(),due.isoformat(),datetime.now(timezone.utc).isoformat()))
    db.commit()

def queue(db,day=AS_OF):
    cur=run(db,'SELECT * FROM worklist ORDER BY referral_id')
    out=[]
    for row in cur.fetchall():
        x=dict(zip([col[0] for col in cur.description],row))
        flags=[]
        if x['possible_duplicate']: flags.append('Possible duplicate')
        if not x['patient_id']: flags.append('Missing patient ID')
        if not x['diagnosis_code']: flags.append('Missing code')
        if x['documents_complete']=='no': flags.append('Missing documents')
        x['issues']=' / '.join(flags)
        # Example administrative rule, configurable for other workflows.
        due=x['next_contact'] or (date.fromisoformat(x['created_date'])+timedelta(days=7)).isoformat()
        x['due_date']=due if x['status']=='Pending' else ''
        x['due']=bool(x['due_date'] and due<=day.isoformat())
        x['as_of']=day.isoformat()
        out.append(x)
    return sorted(out,key=lambda x:(not x['due'],not bool(x['issues']),x['referral_id']))

def export(data,path):
    if not data: return
    with open(path,'w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=data[0].keys())
        writer.writeheader()
        for row in data:
            writer.writerow({k:("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for k,v in row.items()})

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('file',nargs='?',type=Path,default=SAMPLE)
    cli.add_argument('--watch',action='store_true',help='Poll the selected CSV every 30 seconds')
    cli.add_argument('--date',type=date.fromisoformat,default=AS_OF)
    args=cli.parse_args()
    db=connect()
    while True:
        try:
            print(sync(db,args.file),flush=True)
            export(queue(db,args.date),ROOT/'outputs/tableau.csv')
        except (ValueError,OSError) as exc:
            if not args.watch: raise
            print(exc,flush=True)
        if not args.watch: break
        time.sleep(30)
    db.close()
