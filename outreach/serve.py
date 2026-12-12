"""Local demo server. Only fixed outcome and template labels may reach Claude."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

ALLOWED = {
    'Sent email': {'welcome_email', 'no_intro', 'scott_intro'},
    'Left voicemail': {'none'}, 'Spoke by phone': {'none'},
    'No answer': {'none'}, 'Mailed handwritten note': {'none'}
}

def draft(data):
    outcome, template = data['outcome'], data['template']
    if set(data) != {'outcome','template'} or template not in ALLOWED[outcome]:
        raise ValueError('Invalid event')
    body = {'model': os.environ['ANTHROPIC_MODEL'], 'max_tokens': 150,
            'system': 'Draft one factual CRM activity sentence under 200 characters from the supplied event. Never add a donor, reply, date, promise, approval or inferred outcome. Plain text only.',
            'messages':[{'role':'user','content':json.dumps(data)}]}
    request = Request('https://api.anthropic.com/v1/messages', data=json.dumps(body).encode(),
                      headers={'Content-Type':'application/json','anthropic-version':'2023-06-01',
                               'x-api-key':os.environ['ANTHROPIC_API_KEY']})
    with urlopen(request,timeout=12) as response:
        result=json.load(response)['content'][0]['text'].strip()
    if not result or len(result)>240:
        raise ValueError('Incomplete draft')
    return result

class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path!='/proposal' or self.headers.get('Origin') not in (
            'http://127.0.0.1:8765','http://localhost:8765'):
            return self.send_error(403)
        if self.headers.get_content_type()!='application/json':
            return self.send_error(415)
        try:
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<=250:
                return self.send_error(400)
            payload=json.loads(self.rfile.read(size))
            if not isinstance(payload,dict) or set(payload)!={'outcome','template'} or payload['template'] not in ALLOWED.get(payload['outcome'],set()):
                return self.send_error(400)
        except (ValueError,TypeError):
            return self.send_error(400)
        try:
            output=json.dumps({'summary':draft(payload)}).encode()
        except (OSError,KeyError,ValueError,IndexError,TypeError):
            return self.send_error(503,'Draft unavailable')
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(output)))
        self.end_headers()
        self.wfile.write(output)

if __name__=='__main__':
    os.chdir(Path(__file__).resolve().parent.parent)
    print('Open http://127.0.0.1:8765/docket/docket.html')
    ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
