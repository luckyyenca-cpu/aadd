"""Protected task journal. Use operator-controlled storage outside the checkout."""
import argparse
from contextlib import closing
import json
import sqlite3
from provenance import verify_record

NEXT = {None:'Planned','Planned':'Approved','Approved':'Implementing','Implementing':'Verifying',
        'Verifying':'Reviewing','Reviewing':'Ready','Ready':'Released','Blocked':'Planned'}


def transition(database, task, state, actor, scope, commit, reason, evidence=None):
    if not all(isinstance(v,str) and v.strip() for v in (task,actor,scope,commit,reason)):
        raise ValueError('Task metadata required')
    with closing(sqlite3.connect(database)) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS events (task, state, actor, scope, revision, reason, evidence)')
        db.execute('BEGIN IMMEDIATE')
        last = db.execute('SELECT state,actor,scope,revision,evidence FROM events WHERE task=? ORDER BY rowid DESC LIMIT 1',(task,)).fetchone()
        old = last[0] if last else None
        if old == 'Released' or (state != NEXT.get(old) and not (state == 'Blocked' and old and old != 'Blocked')):
            raise ValueError('Illegal transition')
        if last and state != 'Planned' and (scope,commit) != last[2:4]:
            raise ValueError('Scope or revision changed; block and replan')
        if state in ('Reviewing','Ready','Released'):
            if not evidence or evidence.get('commit') != commit:
                raise ValueError('Matching protected evidence required')
            record = verify_record(**evidence)
            if record.get('task') != task:
                raise ValueError('Evidence belongs to another task')
            if record['risk'] == 'R2' and state == 'Ready':
                implementer = db.execute("SELECT actor FROM events WHERE task=? AND state='Implementing' ORDER BY rowid DESC LIMIT 1",(task,)).fetchone()
                if actor == implementer[0]:
                    raise ValueError('Independent reviewer required')
            if old in ('Reviewing','Ready') and last[4] != evidence['digest']:
                raise ValueError('Evidence changed; replan')
        db.execute('INSERT INTO events VALUES (?,?,?,?,?,?,?)',(task,state,actor,scope,commit,reason,(evidence or {}).get('digest')))
    return state


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('database','task','state','actor','scope','commit','reason'):
        p.add_argument('--'+key,required=True)
    p.add_argument('--evidence',help='JSON containing independently pinned path,digest,policy,baseline,commit,run',type=json.loads)
    print(transition(**vars(p.parse_args())))

