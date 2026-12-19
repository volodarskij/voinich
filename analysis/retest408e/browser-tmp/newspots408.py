from pathlib import Path
src=Path('/home/codex/projects/voinich/analysis/retest408e/browser-tmp/view408_last_1612.py').read_text().split(' view([(277,770')[0]
exec(src+"""
 view([[231,3960,3630,0,0.144,"fRos"]],b,1168,1064,1)
 b.close()
""")
