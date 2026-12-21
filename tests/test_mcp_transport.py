"""Real subprocess protocol integration; no model or native Office."""
import asyncio
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SERVER=ROOT/"plugins/comhwal-tutor/tools/mcp_server.py"
EXPECTED={"environment","initialize","status","next_activity","concepts","lesson","quiz",
          "submit_quiz","hint","demo","practice","submit_excel","access_practice","submit_access_sql",
          "mock_start","mock_answer","mock_finish","abandon","practical_start","practical_submit","practical_finish","configure_study","study_plan","access_guide","excel_guide","report_guide","learning_report","assessment_review","resume_guide","guide_coach"}

@unittest.skipUnless(importlib.util.find_spec("mcp"),"optional MCP SDK not installed")
class MCPTransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_stdio_roundtrip_and_restart(self):
        from mcp import Client,StdioServerParameters,stdio_client
        with tempfile.TemporaryDirectory(prefix="comhwal workspace ") as tmp:
            workspace=(Path(tmp)/"learner space").resolve()
            workspace.mkdir()
            params=StdioServerParameters(command=sys.executable,args=[str(SERVER),"--workspace",str(workspace)])
            async def invoke(client,name,**args):
                result=await client.call_tool(name,args)
                self.assertFalse(result.is_error,name)
                if isinstance(result.structured_content,dict):
                    return result.structured_content
                return json.loads(result.content[0].text)
            async with Client(stdio_client(params),read_timeout_seconds=20) as c:
                tools=await c.list_tools()
                self.assertEqual({t.name for t in tools.tools},EXPECTED)
                self.assertEqual((await invoke(c,"environment"))["native_office"],"not-tested")
                initial=await invoke(c,"initialize",grade=2,phase="both",exam_date="2027-01-01")
                self.assertEqual(initial["profile"]["grade"],2)
                q=await invoke(c,"quiz",topic="computer.general")
                self.assertNotIn("answer",q)
                self.assertNotIn("explanation",q)
                self.assertEqual((await invoke(c,"status"))["pending"]["id"],q["id"])
                h=await invoke(c,"hint",task_id=q["id"],level=1)
                self.assertEqual(h["hint_level"],1)
                self.assertNotIn("answer",h)
            async with Client(stdio_client(params),read_timeout_seconds=20) as c:
                self.assertEqual((await invoke(c,"next_activity"))["pending"]["id"],q["id"])
                result=await invoke(c,"submit_quiz",task_id=q["id"],answer=q["choices"].index("실행 중인 프로그램 데이터를 임시 저장")+1,hints=0)
                self.assertTrue(result["passed"])
                self.assertEqual(result["hints"],1)
                self.assertFalse(result["independent"])
                self.assertEqual((await invoke(c,"status"))["attempts"],1)
                demo=await invoke(c,"demo",topic="excel.references")
                exercise=await invoke(c,"practice",topic="excel.references")
                self.assertEqual(Path(demo["path"]).parent,workspace/"demos")
                self.assertEqual(Path(exercise["path"]).parent,workspace/"exercises")
                self.assertTrue(Path(exercise["path"]).is_file())
                self.assertNotIn("checks",exercise)
                await invoke(c,"abandon",task_id=exercise["id"])
                self.assertIsNone((await invoke(c,"status"))["pending"])
                g=await invoke(c,"excel_guide",topic="excel.pivot")
                checkpoint=await invoke(c,"guide_coach",guide_id=g["guide_id"],confirmed_checks=[1])
                self.assertEqual(checkpoint["next_check"],2)
                self.assertFalse(checkpoint["graded"])
                self.assertEqual((await invoke(c,"resume_guide",guide_id=g["guide_id"]))["checkpoint"]["confirmed_checks"],[1])

    async def test_input_types_and_live_assessment_boundary(self):
        from mcp import Client,StdioServerParameters,stdio_client
        with tempfile.TemporaryDirectory() as tmp:
            workspace=Path(tmp).resolve()
            params=StdioServerParameters(command=sys.executable,args=[str(SERVER),"--workspace",str(workspace)])
            async with Client(stdio_client(params),read_timeout_seconds=20) as c:
                async def invoke(name,**args):
                    r=await c.call_tool(name,args)
                    self.assertFalse(r.is_error,name)
                    return r.structured_content if isinstance(r.structured_content,dict) else json.loads(r.content[0].text)
                async def rejected(name,**args):
                    r=await c.call_tool(name,args)
                    self.assertTrue(r.is_error,name)
                await rejected("initialize",grade=True,phase="both",exam_date="2027-01-01")
                await invoke("initialize",grade=1,phase="both",exam_date="2027-01-01")
                q=await invoke("quiz",topic="computer.general")
                state=workspace/".tutor/state.json"
                before=state.read_bytes()
                for value in (True,"2",2.5):
                    await rejected("submit_quiz",task_id=q["id"],answer=value,hints=0)
                await rejected("submit_quiz",task_id=q["id"],answer=2,hints=True)
                self.assertEqual(state.read_bytes(),before)
                await invoke("abandon",task_id=q["id"])
                old=await invoke("mock_start",mode="mini")
                await invoke("mock_finish",task_id=old["id"])
                current=await invoke("mock_start",mode="mini")
                before=state.read_bytes()
                for name,args in [
                    ("lesson",{"concept":"computer.hardware"}),
                    ("hint",{"task_id":current["id"],"level":1}),
                    ("quiz",{"topic":"computer.general"}),
                    ("demo",{"topic":"excel.references"}),
                    ("practice",{"topic":"excel.references"}),
                    ("access_practice",{}),
                    ("access_guide",{"topic":"access.form"}),
                    ("excel_guide",{"topic":"excel.pivot"}),
                    ("configure_study",{"minutes":60,"weekdays":[1,3]}),
                    ("assessment_review",{"assessment_id":old["id"]}),
                    ("mock_answer",{"task_id":current["id"],"number":1,"answer":True}),
                    ("practical_start",{}),
                ]:
                    await rejected(name,**args)
                visible=await invoke("status")
                self.assertEqual(visible["pending"]["id"],current["id"])
                self.assertNotIn("answer",visible["pending"]["current"])
                self.assertNotIn("explanation",visible["pending"]["current"])
                self.assertEqual(state.read_bytes(),before)

if __name__=="__main__":
    unittest.main()
