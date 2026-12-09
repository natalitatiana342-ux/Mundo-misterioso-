import json, os, random, subprocess, tempfile
from pathlib import Path
import requests
from openai import OpenAI
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT=Path(__file__).parent
TMP=Path(tempfile.mkdtemp(prefix="misterio-"))
FMT=os.getenv("VIDEO_FORMAT","long")
SCOPES=["https://www.googleapis.com/auth/youtube.upload"]

def need(*keys):
    missing=[k for k in keys if not os.getenv(k)]
    if missing: raise RuntimeError("Missing secrets: "+", ".join(missing))

def story():
    prompt=f"""Escribe un guion documental ORIGINAL en español para Misterio nuestro mundo.
Formato {FMT}; duración {'45-60 segundos' if FMT=='short' else '6-8 minutos'}.
Escoge un misterio histórico, arqueológico, científico o bíblico que pueda investigarse.
Separa hechos, hipótesis y leyendas; no inventes datos ni copies textos.
Devuelve JSON con title, description, narration, visual_queries (6 búsquedas de clips en inglés), tags (lista)."""
    c=OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    r=c.chat.completions.create(model="gpt-4o-mini",messages=[
      {"role":"system","content":"Eres guionista documental riguroso y creativo."},
      {"role":"user","content":prompt}],response_format={"type":"json_object"},temperature=.8)
    return json.loads(r.choices[0].message.content)

def voice(text):
    url="https://api.elevenlabs.io/v1/text-to-speech/"+os.environ["ELEVENLABS_VOICE_ID"]
    r=requests.post(url,headers={"xi-api-key":os.environ["ELEVENLABS_API_KEY"]},
      json={"text":text,"model_id":"eleven_multilingual_v2"},timeout=180)
    r.raise_for_status()
    p=TMP/"voice.mp3"; p.write_bytes(r.content); return p

def clips(queries):
    headers={"Authorization":os.environ["PEXELS_API_KEY"]}
    paths=[]
    for q in queries[:7]:
      r=requests.get("https://api.pexels.com/videos/search",headers=headers,
        params={"query":q,"per_page":5,"orientation":"portrait" if FMT=="short" else "landscape"},timeout=30)
      r.raise_for_status()
      candidates=[]
      for v in r.json().get("videos",[]):
        candidates += [f for f in v.get("video_files",[]) if f.get("file_type")=="video/mp4" and f.get("width",0)>=720]
      if candidates:
        f=random.choice(candidates)
        d=requests.get(f["link"],timeout=90); d.raise_for_status()
        p=TMP/f"clip{len(paths)}.mp4"; p.write_bytes(d.content); paths.append(p)
    if not paths: raise RuntimeError("No suitable Pexels clips found.")
    return paths

def render(paths,audio):
    w,h=(1080,1920) if FMT=="short" else (1920,1080)
    normalized=[]
    for i,p in enumerate(paths):
      out=TMP/f"n{i}.mp4"
      vf=f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps=30,format=yuv420p"
      subprocess.run(["ffmpeg","-y","-i",str(p),"-t","12","-vf",vf,"-an","-c:v","libx264","-preset","veryfast",str(out)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
      normalized.append(out)
    listing=TMP/"list.txt"
    listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in normalized))
    joined=TMP/"joined.mp4"
    subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(listing),"-c","copy",str(joined)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    out=ROOT/"video.mp4"
    subprocess.run(["ffmpeg","-y","-stream_loop","-1","-i",str(joined),"-i",str(audio),"-map","0:v:0","-map","1:a:0","-shortest","-c:v","libx264","-preset","veryfast","-c:a","aac","-b:a","192k","-movflags","+faststart",str(out)],check=True)
    return out

def upload(path,s):
    creds=Credentials(None,refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
      token_uri="https://oauth2.googleapis.com/token",client_id=os.environ["YOUTUBE_CLIENT_ID"],
      client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],scopes=SCOPES)
    yt=build("youtube","v3",credentials=creds)
    body={"snippet":{"title":s["title"][:100],"description":s["description"][:5000],
      "tags":s.get("tags",[])[:15],"categoryId":"27","defaultLanguage":"es"},
      "status":{"privacyStatus":os.getenv("YOUTUBE_PRIVACY_STATUS","private"),"selfDeclaredMadeForKids":False}}
    result=yt.videos().insert(part="snippet,status",body=body,
      media_body=MediaFileUpload(str(path),chunksize=-1,resumable=True)).execute()
    print("Uploaded: https://youtube.com/watch?v="+result["id"])

def main():
    need("OPENAI_API_KEY","ELEVENLABS_API_KEY","ELEVENLABS_VOICE_ID","PEXELS_API_KEY",
      "YOUTUBE_CLIENT_ID","YOUTUBE_CLIENT_SECRET","YOUTUBE_REFRESH_TOKEN")
    s=story()
    print("Title:",s["title"])
    (ROOT/"latest_script.json").write_text(json.dumps(s,ensure_ascii=False,indent=2))
    audio=voice(s["narration"])
    video=render(clips(s["visual_queries"]),audio)
    upload(video,s)

if __name__=="__main__": main()
