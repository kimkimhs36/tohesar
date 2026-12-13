"""python scripts/salt/cut.py <licensed footage folder> <output folder>
Needs FFmpeg with x264 and Python with NumPy. See CREDITS.md for sources.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile

from score import compose


def run(*args):
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *args], check=True)


def render(raw, out, audio, portrait):
    name = 'portrait' if portrait else 'scope'
    size = '768:1536' if portrait else '1728:972'
    # Frame-accurate offline edit. Follow the bend in the road in the vertical cut.
    salt = 'crop=1080:2160:1776+140*t/6.4:0' if portrait else 'null'
    metal = 'crop=1920:3840:120:0' if portrait else 'crop=2144:1206:8:1250'
    hands = 'crop=1080:2160:1370+580*min(1\\,t/2.4):0' if portrait else 'null'
    warm = ('curves=r=0/0.05 0.38/0.417 0.82/0.92 1/1:'
            'g=0/0.063 0.42/0.41 0.8/0.81 1/0.97:b=0/0.094 0.38/0.39 0.8/0.77 1/0.92')
    dusk = ('curves=r=0/0.043 0.35/0.29 0.75/0.83 1/1:'
            'g=0/0.075 0.35/0.31 0.75/0.73 1/0.96:b=0/0.11 0.35/0.34 0.75/0.66 1/0.87')
    grade = f'scale={size}:flags=lanczos,setsar=1,format=gbrp'
    # Cut on the glint in the spoke. Leave the final five seconds free for the title.
    graph = (
        f'[0:v]setpts=PTS-STARTPTS,{salt},setpts=1.52*PTS,fps=24,{grade},{warm},split[a][b];'
        '[a]trim=end_frame=84,setpts=PTS-STARTPTS[first];'
        '[b]trim=start_frame=96:end_frame=222,setpts=PTS-STARTPTS[last];'
        f'[1:v]{metal},setpts=1.5*(PTS-STARTPTS),fps=24,trim=end_frame=30,{grade},{dusk}[glint];'
        f'[2:v]{hands},setpts=1.25*(PTS-STARTPTS),fps=24,trim=end_frame=96,{grade},{dusk}[turn];'
        '[first][glint][turn][last]concat=n=4:v=1:a=0,'
        'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]'
    )
    video = out / (name + '.mp4')
    run('-filter_complex_threads','4', '-threads','3','-i',raw/'34476128.source',
        '-ss','2.95','-threads','2','-i',raw/'34479400.source',
        '-ss','1.89','-threads','3','-i',raw/'35745345.source','-i',audio,
        '-filter_complex',graph,'-map','[v]','-map','3:a','-c:v','libx264',
        '-preset','fast','-threads','6','-crf','22','-maxrate',
        '1550k' if portrait else '2300k','-bufsize','2400k',
        '-g','48','-r','24','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
        '-c:a','aac','-b:a','128k','-movflags','+faststart',video)
    run('-i',video,'-frames:v','1','-q:v','5',out/(name+'.jpg'))


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('raw',type=Path)
    cli.add_argument('out',type=Path)
    args = cli.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        score = Path(folder) / 'salt.wav'
        compose(score)
        for vertical in (True, False):
            render(args.raw, args.out, score, vertical)
