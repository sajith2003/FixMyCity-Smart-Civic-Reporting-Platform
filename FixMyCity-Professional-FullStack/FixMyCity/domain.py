from app import rows,one,field,num,require,now,Err
import base64,binascii,math
NAME='FixMyCity'; PORT=8002; PASSWORD='FixMyCity123!'
ACCOUNTS=[('Sajith','citizen@fixmycity.demo','member'),('Jihaa','officer@fixmycity.demo','officer'),('Sajith Admin','admin@fixmycity.demo','admin'),('Jihaa Admin','jihaa@fixmycity.demo','admin')]
CATEGORIES=['Road damage','Streetlight','Waste','Water leak','Accessibility','Other']
PRIORITIES=['low','normal','high','urgent']
TRANSITIONS={'submitted':['in_review','rejected'],'in_review':['in_progress','rejected'],'in_progress':['resolved'],'resolved':['in_review'],'rejected':['in_review']}
SCHEMA='''CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY,author INTEGER NOT NULL REFERENCES users(id),title TEXT NOT NULL,category TEXT NOT NULL,description TEXT NOT NULL,location TEXT NOT NULL,lat REAL,lon REAL,photo TEXT,status TEXT NOT NULL DEFAULT 'submitted',assigned INTEGER REFERENCES users(id),created TEXT NOT NULL,updated TEXT NOT NULL,priority TEXT NOT NULL DEFAULT 'normal');
CREATE TABLE IF NOT EXISTS votes(report INTEGER REFERENCES reports(id),user_id INTEGER REFERENCES users(id),PRIMARY KEY(report,user_id));
CREATE TABLE IF NOT EXISTS comments(id INTEGER PRIMARY KEY,report INTEGER REFERENCES reports(id),author INTEGER REFERENCES users(id),body TEXT NOT NULL,created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY,report INTEGER REFERENCES reports(id),actor INTEGER REFERENCES users(id),status TEXT NOT NULL,note TEXT NOT NULL,created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS watches(report INTEGER REFERENCES reports(id),user_id INTEGER REFERENCES users(id),PRIMARY KEY(report,user_id));
CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id),report INTEGER REFERENCES reports(id),message TEXT NOT NULL,created TEXT NOT NULL,seen INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS notices(id INTEGER PRIMARY KEY,author INTEGER REFERENCES users(id),title TEXT NOT NULL,body TEXT NOT NULL,created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,actor INTEGER REFERENCES users(id),action TEXT NOT NULL,detail TEXT NOT NULL,created TEXT NOT NULL);'''
def migrate(c):
    if 'priority' not in [r['name'] for r in c.execute('PRAGMA table_info(reports)')]: c.execute("ALTER TABLE reports ADD COLUMN priority TEXT NOT NULL DEFAULT 'normal'")
def on_register(c,uid):
    c.execute('INSERT INTO notifications(user_id,message,created) VALUES(?,?,?)',(uid,'Welcome to FixMyCity. Report a public issue to get started.',now()))
def log(c,uid,action,detail): c.execute('INSERT INTO audit(actor,action,detail,created) VALUES(?,?,?,?)',(uid,action,detail,now()))
def notify(c,rid,actor,message,extra=()):
    r=one(c,'SELECT author,assigned FROM reports WHERE id=?',(rid,)); targets={r['author'],r['assigned'],*extra,*[x['user_id'] for x in rows(c,'SELECT user_id FROM watches WHERE report=?',(rid,))]}
    for uid in targets-{None,actor}: c.execute('INSERT INTO notifications(user_id,report,message,created) VALUES(?,?,?,?)',(uid,rid,message,now()))
def history(c,rid,uid,status,note): c.execute('INSERT INTO history(report,actor,status,note,created) VALUES(?,?,?,?,?)',(rid,uid,status,note,now()))
def seed(c,ids):
    samples=[('Pothole near the public library','Road damage','A deep pothole beside the bus stop needs attention.','Kandy',7.2906,80.6337,'submitted','high'),('Dark pedestrian crossing','Streetlight','Streetlights are not working near the market crossing.','Vavuniya',8.7514,80.4971,'in_progress','urgent'),('Overflowing community waste bins','Waste','Bins near the community centre have been cleared.','Colombo',6.9271,79.8612,'resolved','normal'),('Leaking roadside water pipe','Water leak','Water is flowing across the public footpath.','Jaffna',9.6615,80.0255,'in_review','high'),('Damaged wheelchair ramp','Accessibility','The ramp at the public entrance needs resurfacing.','Mannar',8.981,79.904,'submitted','normal'),('Blocked stormwater drain','Other','Leaves and debris are blocking the roadside drain.','Trincomalee',8.5874,81.2152,'in_progress','normal')]
    for n,(t,cat,desc,loc,lat,lon,s,priority) in enumerate(samples):
        author=ids[0] if n%2==0 else ids[1]; i=c.execute('INSERT INTO reports(author,title,category,description,location,lat,lon,status,assigned,created,updated,priority) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(author,t,cat,desc,loc,lat,lon,s,ids[1] if s!='submitted' else None,now(),now(),priority)).lastrowid
        history(c,i,author,'submitted','Report filed')
        for step in ['in_review','in_progress','resolved'][:{'submitted':0,'in_review':1,'in_progress':2,'resolved':3}[s]]: history(c,i,ids[1],step,{'in_review':'Issue verified by the civic team.','in_progress':'Repair work scheduled.','resolved':'Work completed.'}[step])
        if n%2: c.execute('INSERT INTO votes VALUES(?,?)',(i,ids[0]))
    c.execute('INSERT INTO notices(author,title,body,created) VALUES(?,?,?,?)',(ids[2],'Welcome to the community workspace','This is a demonstration city. Report, follow and resolve public infrastructure issues together.',now()))
    on_register(c,ids[0]); log(c,ids[2],'workspace_initialized','Illustrative reports loaded')
def handle(c,u,m,p,d):
    uid=u['id']; staff=u['role'] in ('officer','admin'); admin=u['role']=='admin'
    if m=='GET' and p=='/api/state':
        r=rows(c,'''SELECT r.*,u.name author_name,a.name assigned_name,(SELECT COUNT(*) FROM votes v WHERE v.report=r.id) votes,(SELECT COUNT(*) FROM votes v WHERE v.report=r.id AND v.user_id=?) voted,(SELECT COUNT(*) FROM watches w WHERE w.report=r.id AND w.user_id=?) watched FROM reports r JOIN users u ON u.id=r.author LEFT JOIN users a ON a.id=r.assigned ORDER BY r.id DESC''',(uid,uid))
        for x in r:
            x['comments']=rows(c,'SELECT c.*,u.name FROM comments c JOIN users u ON u.id=c.author WHERE report=? ORDER BY c.id',(x['id'],)); x['history']=rows(c,'SELECT h.*,u.name FROM history h JOIN users u ON u.id=h.actor WHERE report=? ORDER BY h.id',(x['id'],))
        return {'reports':r,'categories':CATEGORIES,'notifications':rows(c,'SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 100',(uid,)),'notices':rows(c,'SELECT n.*,u.name FROM notices n JOIN users u ON u.id=n.author ORDER BY n.id DESC LIMIT 20'),'staff':rows(c,"SELECT id,name,role FROM users WHERE role IN ('officer','admin') ORDER BY name") if staff else [],'audit':rows(c,'SELECT a.*,u.name FROM audit a JOIN users u ON u.id=a.actor ORDER BY a.id DESC LIMIT 100') if admin else []}
    require(m=='POST','Not found.',404)
    if p=='/api/notifications/read': c.execute('UPDATE notifications SET seen=1 WHERE user_id=?',(uid,)); return {'ok':True}
    if p=='/api/notice':
        require(admin); title=field(d,'title',100); body=field(d,'body',1000); c.execute('INSERT INTO notices(author,title,body,created) VALUES(?,?,?,?)',(uid,title,body,now())); log(c,uid,'notice_published',title); return {'ok':True}
    if p=='/api/report':
        cat=field(d,'category',40); require(cat in CATEGORIES,'Invalid category.',400); lat=d.get('lat'); lon=d.get('lon'); require((lat is None and lon is None) or (type(lat) in (float,int) and type(lon) in (float,int) and math.isfinite(lat) and math.isfinite(lon) and -90<=lat<=90 and -180<=lon<=180),'Invalid coordinates.',400)
        photo=d.get('photo',''); require(isinstance(photo,str) and len(photo)<=1000000,'Image too large.',400)
        if photo:
            try:
                prefix,body=photo.split(',',1); raw=base64.b64decode(body,validate=True); require((prefix=='data:image/png;base64' and raw.startswith(b'\x89PNG\r\n\x1a\n')) or (prefix=='data:image/jpeg;base64' and raw.startswith(b'\xff\xd8\xff')),'Use PNG or JPEG.',400)
            except (ValueError,binascii.Error):raise Err(400,'Invalid image.')
        i=c.execute('INSERT INTO reports(author,title,category,description,location,lat,lon,photo,created,updated) VALUES(?,?,?,?,?,?,?,?,?,?)',(uid,field(d,'title',100),cat,field(d,'description',1200),field(d,'location',120),lat,lon,photo,now(),now())).lastrowid; history(c,i,uid,'submitted','Report filed'); log(c,uid,'report_created',f'FMC-{i:04d}'); return {'ok':True,'id':i}
    rid=num(d,'id'); r=one(c,'SELECT * FROM reports WHERE id=?',(rid,)); require(r,'Report not found.',404)
    if p in ('/api/vote','/api/watch'):
        table='votes' if p.endswith('vote') else 'watches'
        if one(c,f'SELECT * FROM {table} WHERE report=? AND user_id=?',(rid,uid)): c.execute(f'DELETE FROM {table} WHERE report=? AND user_id=?',(rid,uid))
        else:c.execute(f'INSERT INTO {table} VALUES(?,?)',(rid,uid))
    elif p=='/api/comment':
        c.execute('INSERT INTO comments(report,author,body,created) VALUES(?,?,?,?)',(rid,uid,field(d,'body',800),now())); notify(c,rid,uid,f'New comment on FMC-{rid:04d}.')
    elif p=='/api/status':
        require(staff); s=field(d,'status',30); require(s in TRANSITIONS[r['status']],'Invalid status transition.',409); require(admin or r['assigned'] in (None,uid),'Assigned to another officer.',403); note=field(d,'note',500); c.execute('UPDATE reports SET status=?,assigned=?,updated=? WHERE id=?',(s,r['assigned'] or uid,now(),rid)); history(c,rid,uid,s,note); notify(c,rid,uid,f'FMC-{rid:04d} moved to {s.replace("_"," ")}.'); log(c,uid,'status_changed',f'FMC-{rid:04d}: {s}')
    elif p=='/api/triage':
        require(admin); priority=field(d,'priority',20); require(priority in PRIORITIES,'Invalid priority.',400); assigned=d.get('assigned'); require(assigned is None or (type(assigned)==int and one(c,"SELECT id FROM users WHERE id=? AND role IN ('officer','admin')",(assigned,))),'Invalid assignee.',400); c.execute('UPDATE reports SET assigned=?,priority=?,updated=? WHERE id=?',(assigned,priority,now(),rid)); history(c,rid,uid,r['status'],f'Triage updated: {priority} priority; '+('assigned to staff' if assigned else 'unassigned')); notify(c,rid,uid,f'Triage updated for FMC-{rid:04d}.',extra=(assigned,r['assigned'])); log(c,uid,'triage_updated',f'FMC-{rid:04d}: {priority}')
    elif p=='/api/moderate':
        require(admin); cid=num(d,'comment_id'); require(one(c,'SELECT id FROM comments WHERE id=? AND report=?',(cid,rid)),'Comment not found.',404); c.execute('DELETE FROM comments WHERE id=?',(cid,)); log(c,uid,'comment_removed',f'FMC-{rid:04d}, comment {cid}')
    else:raise Err(404,'Not found.')
    return {'ok':True}
