"""Educational production scheduler. Run with Python 3; GUI needs tkinter."""
import heapq
from datetime import date

PRIORITIES = {'Urgent': 1, 'High': 2, 'Normal': 3, 'Low': 4}
MACHINES = ('Line A', 'Line B')

class Scheduler:
    def __init__(self):
        self.jobs = {}
        self.heaps = {m: [] for m in MACHINES}
        self.active = {m: None for m in MACHINES}
        self.sequence = 0

    def key(self, job):
        return (PRIORITIES[job['priority']], job['deadline'], job['arrival'], job['id'])

    def add(self, job_id, customer, quantity, machine, priority, deadline):
        if not job_id.strip() or job_id in self.jobs:
            raise ValueError('Job ID must be nonempty and unique.')
        if not customer.strip() or quantity <= 0 or machine not in MACHINES or priority not in PRIORITIES:
            raise ValueError('Invalid job details.')
        deadline = date.fromisoformat(deadline).isoformat()
        self.sequence += 1
        job = dict(id=job_id, customer=customer, quantity=quantity, machine=machine,
                   priority=priority, deadline=deadline, arrival=self.sequence, status='Pending')
        self.jobs[job_id] = job
        heapq.heappush(self.heaps[machine], self.key(job))

    def update(self, job_id, priority):
        if job_id not in self.jobs or priority not in PRIORITIES:
            raise ValueError('Invalid job ID or priority.')
        job = self.jobs[job_id]
        if job['status'] != 'Pending':
            raise ValueError('Only pending jobs can be reprioritized.')
        job['priority'] = priority
        heap = self.heaps[job['machine']]
        # Rebuild from the existing pending entries, not the full job history.
        heap[:] = [self.key(self.jobs[entry[3]]) for entry in heap]
        heapq.heapify(heap)

    def hold(self, job_id):
        job = self.jobs[job_id]
        if job['status'] != 'Pending':
            raise ValueError('Only pending jobs can be placed on hold.')
        heap = self.heaps[job['machine']]
        heap[:] = [entry for entry in heap if entry[3] != job_id]
        heapq.heapify(heap)
        job['status'] = 'Quality hold'

    def release(self, job_id):
        job = self.jobs[job_id]
        if job['status'] != 'Quality hold':
            raise ValueError('Only held jobs can be released.')
        heapq.heappush(self.heaps[job['machine']], self.key(job))
        job['status'] = 'Pending'

    def start(self, machine):
        if self.active[machine] is not None or not self.heaps[machine]:
            return None
        job_id = heapq.heappop(self.heaps[machine])[3]
        self.jobs[job_id]['status'] = 'In progress'
        self.active[machine] = job_id
        return job_id

    def complete(self, machine):
        job_id = self.active[machine]
        if job_id is None:
            return None
        self.jobs[job_id]['status'] = 'Completed'
        self.active[machine] = None
        return job_id

    def pending_order(self, machine):
        return [entry[3] for entry in sorted(self.heaps[machine])]


def sample():
    s = Scheduler()
    for row in [('1001','Customer A',50000,'Line A','Normal','2026-12-18'),
                ('1002','Customer B',5000,'Line B','High','2026-12-17'),
                ('1003','Customer C',100000,'Line A','Low','2026-12-19'),
                ('1004','Customer D',25000,'Line A','Urgent','2026-12-16'),
                ('1005','Customer E',10000,'Line B','Normal','2026-12-18')]:
        s.add(*row)
    return s


def self_test():
    s = sample()
    assert s.pending_order('Line A') == ['1004','1001','1003']
    assert s.pending_order('Line B') == ['1002','1005']
    print('T1 PASS: priority order and machine separation')
    assert s.start('Line A') == '1004'
    s.add('1006','Customer F',1000,'Line A','Urgent','2026-12-15')
    assert s.start('Line A') is None and s.active['Line A'] == '1004'
    assert s.start('Line B') == '1002'
    print('T2 PASS: busy machine, non-preemption, independent dispatch')
    assert s.complete('Line A') == '1004' and s.start('Line A') == '1006'
    print('T3 PASS: completion releases machine')
    s.update('1003','High')
    assert s.pending_order('Line A') == ['1003','1001']
    print('T4 PASS: priority update')
    t = Scheduler()
    for jid, deadline in [('A','2026-12-19'),('B','2026-12-18'),('C','2026-12-18')]:
        t.add(jid,'Test',1,'Line A','High',deadline)
    assert t.pending_order('Line A') == ['B','C','A']
    print('T5 PASS: deadline and arrival tie-breaks')
    try:
        t.add('A','Test',1,'Line A','High','2026-12-19')
    except ValueError:
        pass
    else:
        raise AssertionError('Duplicate accepted')
    assert t.start('Line B') is None and t.complete('Line B') is None
    print('T6 PASS: duplicate ID and empty queue')
    q = sample()
    q.hold('1004')
    assert q.jobs['1004']['status'] == 'Quality hold'
    assert q.start('Line A') == '1001'
    q.release('1004')
    assert q.start('Line A') is None
    q.complete('Line A')
    assert q.start('Line A') == '1004'
    print('T7 PASS: quality hold blocks dispatch; release restores eligibility')
    print('All seven test groups passed.')


def gui():
    import tkinter as tk
    from tkinter import ttk, messagebox
    s = sample()
    root = tk.Tk()
    root.title('Production Scheduling and Quality Control System')
    root.geometry('1060x590')
    frame = ttk.Frame(root, padding=12)
    frame.pack(fill='both', expand=True)
    ttk.Label(frame, text='Production Scheduling and Quality Control', font=('Arial', 18, 'bold')).pack(anchor='w')
    form = ttk.Frame(frame); form.pack(fill='x', pady=10)
    fields = {}
    for i,(label, default) in enumerate([('Job ID','1006'),('Customer','Customer F'),('Quantity','1000'),('Machine','Line A'),('Priority','Urgent'),('Deadline','2026-12-15')]):
        ttk.Label(form,text=label).grid(row=0,column=i,sticky='w',padx=3)
        v=tk.StringVar(value=default); fields[label]=v
        options=MACHINES if label=='Machine' else tuple(PRIORITIES) if label=='Priority' else None
        w=ttk.Combobox(form,textvariable=v,values=options,state='readonly',width=13) if options else ttk.Entry(form,textvariable=v,width=15)
        w.grid(row=1,column=i,padx=3,pady=4)
    cols=('id','customer','quantity','machine','priority','deadline','status')
    table=ttk.Treeview(frame,columns=cols,show='headings',height=15)
    for c,w in zip(cols,[80,150,100,100,100,130,130]):
        table.heading(c,text=c.title()); table.column(c,width=w,anchor='center')
    table.pack(fill='both',expand=True)
    state=tk.StringVar(); ttk.Label(frame,textvariable=state).pack(anchor='w',pady=8)
    def refresh():
        table.delete(*table.get_children())
        ordered=[j for m in MACHINES for j in s.pending_order(m)]
        ordered += [j for j in s.jobs if s.jobs[j]['status']!='Pending']
        for jid in ordered:
            job=s.jobs[jid]; table.insert('', 'end', values=[job[c] for c in cols])
        state.set(' | '.join(f'{m}: {s.active[m] or "Available"}' for m in MACHINES))
    def run(action):
        try: action(); refresh()
        except (ValueError,KeyError) as e: messagebox.showerror('Invalid operation',str(e))
    def add():
        s.add(fields['Job ID'].get(),fields['Customer'].get(),int(fields['Quantity'].get()),fields['Machine'].get(),fields['Priority'].get(),fields['Deadline'].get())
    controls=ttk.Frame(frame); controls.pack(fill='x',pady=6)
    for label,action in [('Add job',add),('Update priority',lambda:s.update(fields['Job ID'].get(),fields['Priority'].get())),('Quality hold',lambda:s.hold(fields['Job ID'].get())),('Release hold',lambda:s.release(fields['Job ID'].get())),('Start next',lambda:s.start(fields['Machine'].get())),('Complete active',lambda:s.complete(fields['Machine'].get()))]:
        ttk.Button(controls,text=label,command=lambda a=action:run(a)).pack(side='left',padx=5)
    refresh(); root.mainloop()

if __name__ == '__main__':
    import sys
    self_test() if '--test' in sys.argv else gui()
