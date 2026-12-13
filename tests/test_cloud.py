from unittest.mock import patch
import os, unittest
from fastapi.testclient import TestClient
from backend import hosted as h, cloud_search as m
import numpy as np

class MockEncoder:
    def embed(self, texts, **kwargs):
        return iter([np.ones(3) for _ in texts])
    def run(self, q, text):
        return np.array([float("annual leave" in text)])

class CloudTests(unittest.TestCase):
    def test_owner(self):
        with patch.dict(os.environ,dict(AWS_REGION="ap-southeast-2",BEDROCK_MODEL_ID="test",
             AWS_BEARER_TOKEN_BEDROCK="test",VERITAS_OWNER_TOKEN="x"*32)), patch.object(m,"models",(MockEncoder(),MockEncoder())), patch.object(h,"last_request",-100), patch("boto3.client") as client, TestClient(h.app,base_url="https://testserver") as c:
            self.assertTrue(c.get("/documents").json()["cloud"])
            self.assertTrue(c.post("/index").is_success)
            q=dict(question="annual leave",generate=True,compare=True,selected=list(h.samples)[1:])
            self.assertEqual(c.post("/ask",json=q).status_code,403)
            client.assert_not_called()
            client.return_value.converse.return_value={"output":{"message":{"content":[{"text":"15 days [S1]."}]}}}
            headers={"X-Veritas-Owner":"x"*32}
            self.assertEqual(c.post("/ask",json=q,headers=headers).json()["answer"],"15 days [S1].")
            self.assertEqual(c.post("/ask",json=q,headers=headers).status_code,429)
            client.return_value.converse.assert_called_once()
