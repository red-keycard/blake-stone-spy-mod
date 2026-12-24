import json, sys
base = {"res": [1920, 1080], "hfov": 74, "scale": 0.75, "grip": [0.068, 0.33, -0.125], "aim": [0.11, 0.035, 0.0],
        "samples": 48, "glove": [0.03, 0.03, 0.034], "sleeve": [0.035, 0.037, 0.043]}
T = {"grip": [0.035, 0.30, -0.088], "aim": [0.32, 0.38, -0.85]}
H = {"grip": [0.052, 0.315, -0.107], "aim": [0.22, 0.2, -0.42]}
F = {
 'idle': {},
 'fire1': {"slide_back": 0.019, "flash": 0.55, "aim": [0.11, 0.095, 0.0], "grip": [0.068, 0.318, -0.122]},
 'fire2': {"slide_back": 0.021, "aim": [0.11, 0.105, 0.0], "grip": [0.068, 0.315, -0.121]},
 'fire3': {"slide_back": 0.007, "aim": [0.11, 0.06, 0.0], "grip": [0.068, 0.325, -0.124]},
 'rl_half': dict(H),
 'rl_tilt': dict(T),
 'rl_out1': dict(T, left_hidden=True, mag='drop', mag_drop=0.03),
 'rl_out2': dict(T, left_hidden=True, mag='drop', mag_drop=0.10, mag_rot=0.35),
 'rl_empty': dict(T, left_hidden=True, mag='none'),
 'rl_in1': dict(T, left_hidden=True, mag='drop', mag_drop=0.08),
 'rl_in2': dict(T, left_hidden=True, mag='drop', mag_drop=0.03),
 'rl_in3': dict(T, left_hidden=True),
 'rl_rack': dict(T, left_hidden=True, slide_back=0.021),
 'rl_back': dict(H),
}
name = sys.argv[1]; low = len(sys.argv) > 2
j = dict(base); j.update(F[name]); j['out'] = f'/tmp/hdg/{name}.png'
if low:
    j['res'] = [960, 540]; j['samples'] = 12
print(json.dumps(j))
