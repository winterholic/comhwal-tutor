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
          "submit_quiz","demo","practice","submit_excel","access_practice","submit_access_sql",
          "mock_start","mock_answer","mock_finish","abandon","practical_start","practical_submit","practical_finish","configure_study","study_plan","access_guide","excel_guide","report_guide","learning_report","assessment_review","resume_guide"}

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
            async with Client(stdio_client(params),read_timeout_seconds=20) as c:
                self.assertEqual((await invoke(c,"next_activity"))["pending"]["id"],q["id"])
                result=await invoke(c,"submit_quiz",task_id=q["id"],answer=q["choices"].index("실행 중인 프로그램 데이터를 임시 저장")+1,hints=0)
                self.assertTrue(result["passed"])
                self.assertEqual((await invoke(c,"status"))["attempts"],1)
                demo=await invoke(c,"demo",topic="excel.references")
                exercise=await invoke(c,"practice",topic="excel.references")
                self.assertEqual(Path(demo["path"]).parent,workspace/"demos")
                self.assertEqual(Path(exercise["path"]).parent,workspace/"exercises")
                self.assertTrue(Path(exercise["path"]).is_file())
                self.assertNotIn("checks",exercise)
                await invoke(c,"abandon",task_id=exercise["id"])
                self.assertIsNone((await invoke(c,"status"))["pending"])

if __name__=="__main__":
    unittest.main()
