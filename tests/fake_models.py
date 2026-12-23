"""Stand-in for OpenRouter's Decisions API and an OpenAI-compatible chat API, for local tests."""
import json, sys, re
from http.server import BaseHTTPRequestHandler, HTTPServer
LOG = sys.argv[2]
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        with open(LOG, 'a') as f:
            f.write(json.dumps({"path": self.path, "auth": self.headers.get('Authorization'), "body": body}) + "\n")
        if self.path.endswith('/decisions') or self.path.endswith('/systemone'):
            answers = {}
            for k, q in body['questions'].items():
                if k.endswith('3'):
                    answers[k] = {"type": "refusal"}
                    continue
                p = 0.91 if re.search(r'ukrain|kyiv|russia', q['instructions'], re.I) else 0.12
                answers[k] = {"type": "noul", "noul": p, "confidence": 0.9}
            out = {"id": "gen-dec-test", "model": body['model'], "answers": answers, "usage": {"input_tokens": 100, "cost": 0.000004}}
        elif 'recommend RSS feeds' in body['messages'][0]['content']:
            feeds = [{"name": "Nature Physics", "url": "https://www.nature.com/nphys/", "why": "physics research"},
                     {"name": "Invented", "url": "https://quantum-news-daily.invalid/feed.xml", "why": "made up"},
                     {"name": "Rust blog", "url": "https://blog.rust-lang.org/feed.xml", "why": "already subscribed?"},
                     {"name": "Not a URL", "url": "ftp://x", "why": "bad"},
                     {"name": "Guardian Science", "url": "https://www.theguardian.com/science", "why": "science news"}]
            out = {"choices": [{"message": {"content": "```json\n" + json.dumps({"feeds": feeds}) + "\n```"}}]}
        elif 'THUMBS UP' in body['messages'][1]['content']:
            out = {"choices": [{"message": {"content": "<think>reading votes</think>\nLikes: war in Ukraine, Russia, ceasefire diplomacy.\nDislikes: Brazilian crime news.\nNotes: reads English and Portuguese."}}]}
        else:
            ids = re.findall(r'^(\d+): ', body['messages'][1]['content'], re.M)
            scores = {i: 75 for i in ids}
            out = {"choices": [{"message": {"content": "<think>ok</think>```json\n" + json.dumps({"scores": scores}) + "\n```"}}]}
        data = json.dumps(out).encode()
        self.send_response(200); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data)
    def log_message(self, *a): pass
HTTPServer(('127.0.0.1', int(sys.argv[1])), H).serve_forever()
