"""Sessions survive a restart only if the SessionService has storage behind it.
Two separate Python processes: the first writes state, the second (a brand new process) reads it.
InMemorySessionService forgets everything; SqliteSessionService (a file) keeps it.
"""
import asyncio
import subprocess
import sys
import tempfile
from pathlib import Path

DB = Path(tempfile.gettempdir()) / "adk-demo-sessions.db"

WRITE = f'''
import asyncio
from google.adk.events import Event, EventActions
from google.adk.sessions import InMemorySessionService
from google.adk.sessions.sqlite_session_service import SqliteSessionService
async def main():
    for name, svc in [("in-memory", InMemorySessionService()), ("sqlite", SqliteSessionService(db_path="{DB}"))]:
        s = await svc.create_session(app_name="trips", user_id="priya", session_id="lisbon-offsite")
        await svc.append_event(s, Event(author="trip_desk", invocation_id="i1",
                                        actions=EventActions(state_delta={{"hotel": "Hotel Alfama", "user:diet": "vegetarian"}})))
        print(f"process 1, {{name:<9}}: wrote", (await svc.get_session(app_name="trips", user_id="priya", session_id="lisbon-offsite")).state)
asyncio.run(main())
'''
READ = f'''
import asyncio
from google.adk.sessions import InMemorySessionService
from google.adk.sessions.sqlite_session_service import SqliteSessionService
async def main():
    for name, svc in [("in-memory", InMemorySessionService()), ("sqlite", SqliteSessionService(db_path="{DB}"))]:
        s = await svc.get_session(app_name="trips", user_id="priya", session_id="lisbon-offsite")
        print(f"process 2, {{name:<9}}:", "session not found" if s is None else f"found {{len(s.events)}} event(s), state {{s.state}}")
asyncio.run(main())
'''

DB.unlink(missing_ok=True)
for code in (WRITE, READ):
    r = subprocess.run([sys.executable, "-c", "import logging, warnings; warnings.filterwarnings('ignore'); logging.disable(logging.WARNING)\n" + code],
                       capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip()[-400:])
DB.unlink(missing_ok=True)
