"""Offline timing experiment only. No network or live camera dispatch."""
import re,subprocess
import imageio_ffmpeg
TARGET=(0.,.37,1.73)
FILTER="setpts=PTS-STARTPTS,select='eq(n,0)+eq(selected_n,1)*gte(t,0.37)+eq(selected_n,2)*gte(t,1.73)',showinfo"
def fixture_timestamps(fps,staggered):
    if type(fps) is not int or not 5<=fps<=60:raise ValueError('FPS_INVALID')
    # Use one synthetic stream, preserve actual source PTS, not repeated output frames.
    vf=FILTER if staggered else "setpts=PTS-STARTPTS,select='eq(n,0)+eq(selected_n,1)*gte(t,1)+eq(selected_n,2)*gte(t,2)',showinfo"
    args=[imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-hide_banner','-loglevel','info','-f','lavfi','-i',f'testsrc2=size=160x90:rate={fps}:duration=3','-vf',vf,'-frames:v','3','-fps_mode','passthrough','-threads','1','-f','null','-']
    r=subprocess.run(args,capture_output=True,timeout=10,check=True)
    times=[float(x) for x in re.findall(rb'\bn:\s*\d+\s+pts:\s*-?\d+\s+pts_time:\s*([0-9.]+)',r.stderr)]
    if len(times)!=3 or not 0<=times[0]<times[1]<times[2]<=2.2:raise ValueError('INVALID_FIXTURE_TIMESTAMPS')
    return times
def coverage(times,period,duty):
    # Illustrative phase model: each frame is either completely readable or not.
    # Actual LED/display and camera exposure behavior has not been measured.
    phases=[period*i/1000 for i in range(1000)]
    counts=[sum((p+t)%period<period*duty for t in times) for p in phases]
    return {'at_least_one':sum(x>=1 for x in counts)/1000,'at_least_two':sum(x>=2 for x in counts)/1000}


def observed_pts(stderr):
    if not isinstance(stderr,bytes) or len(stderr)>262144:return []
    return [float(x) for x in re.findall(rb'\bn:\s*\d+\s+pts:\s*-?\d+\s+pts_time:\s*([0-9.]+)',stderr)]
