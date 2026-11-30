import json,sys,urllib.request,subprocess
VOICE='NWqMOQLlMBaUbjKYdhbW'
parts=json.load(open(sys.argv[1])); out=sys.argv[2]
print('caracteres:',sum(len(p) for p in parts))
for i,t in enumerate(parts):
    body={"text":t,"model_id":"eleven_multilingual_v2",
      "voice_settings":{"stability":0.45,"similarity_boost":0.75,"style":0.15},
      "previous_text":parts[i-1] if i else None,"next_text":parts[i+1] if i+1<len(parts) else None}
    req=urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{VOICE}?output_format=mp3_44100_128',
      data=json.dumps(body).encode(),headers={'xi-api-key':'sk_placeholder','Content-Type':'application/json'})
    try: data=urllib.request.urlopen(req,timeout=180).read()
    except urllib.error.HTTPError as e: print(i+1,e.code,e.read()[:300]); continue
    fn=f'{out}/parte{i+1}.mp3'; open(fn,'wb').write(data)
    d=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',fn],capture_output=True,text=True).stdout.strip()
    print(fn,d)
