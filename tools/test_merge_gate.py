import json, subprocess, tempfile, os
BASE={'number':151,'head_sha':'3ec79ea67b','draft':False,'ci_green':True,'builder':'Gamma','delta_verdict_id':111,'gamma_release_id':222}
GOOD=[{'id':111,'body':'מאת: Delta\n## פסק PR151 head 3ec79ea6 עבר'},{'id':222,'body':'מאת: Gamma\n## שחרור PR151 head 3ec79ea6'}]
def run(pr,board):
    with tempfile.TemporaryDirectory() as d:
        json.dump(pr,open(d+'/pr.json','w')); json.dump(board,open(d+'/board.json','w'))
        r=subprocess.run(['python3','tools/merge_gate_check.py',d+'/pr.json',d+'/board.json'],capture_output=True,text=True)
        return r.returncode
assert run(BASE,GOOD)==0
assert run(BASE,[])==1
assert run(BASE,[{'id':999,'body':GOOD[0]['body']},GOOD[1]])==1  # spoofed free-text identity, wrong id
assert run(BASE,[GOOD[0]])==1  # no release
assert run({**BASE,'ci_green':False},GOOD)==1
assert run({**BASE,'builder':'Delta'},GOOD)==1  # self verdict
print('merge gate tests ok')
