import os; os.environ['OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS'] = '0'
import cv2, numpy as np, glob, sys, time

SHOW = 1.5
MIRROR = True
DELAY, REC_SEC = 5, 12
N_PAIRS = 10
SBS = False
CAM = 0
CAM_L, CAM_R = 1, 2
W, H = 640, 480
BOARD, SQ = (9, 6), 25.0
GT = {'tinggi orang': 165, 'objek panjang': 13, 'objek lebar': 7, 'objek tinggi': 0}

gray = lambda x: cv2.cvtColor(x, cv2.COLOR_BGR2GRAY)
CAPS = []

def win(name, eyes=1):
    cv2.namedWindow(name, cv2.WINDOW_NORMAL); cv2.resizeWindow(name, int(eyes * W * SHOW), int(H * SHOW))

def mir(v, eyes=1):
    if not MIRROR: return v
    w = v.shape[1] // eyes
    return np.hstack([cv2.flip(v[:, i * w:(i + 1) * w], 1) for i in range(eyes)])

def cams(ids, w, h):
    for be in (cv2.CAP_DSHOW, cv2.CAP_MSMF):
        got = {}
        for i in sorted(ids, reverse=True):
            print(f'membuka kamera {i} (backend {be})...')
            c = cv2.VideoCapture(i, be)
            if c.isOpened():
                c.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
                c.set(3, w); c.set(4, h); c.set(cv2.CAP_PROP_AUTOFOCUS, 1)
                if any(c.read()[0] for _ in range(30)): got[i] = c; continue
            print(f'backend {be}: kamera {i} gagal'); c.release(); break
        else:
            print(f'kamera {ids} terbuka dengan backend {be}'); CAPS[:] = got.values(); return [got[i] for i in ids]
        for c in got.values(): c.release()
    raise SystemExit(f'Kamera {ids} tidak bisa dibuka bersamaan. Restart kernel, ganti port USB, tutup aplikasi lain, atau cek MODE = "list".')

def open_src(video=None):
    if video:
        c = cv2.VideoCapture(video)
        if not c.isOpened(): raise SystemExit(f'Video {video} tidak bisa dibuka.')
    elif SBS: c = cams([CAM], 2 * W, H)[0]
    else:
        cl, cr = cams([CAM_L, CAM_R], W, H)
        def read2():
            if not (cl.grab() and cr.grab()): raise SystemExit('Gagal membaca gambar dari salah satu kamera (cek kabel/port USB).')
            return [cv2.resize(x.retrieve()[1], (W, H)) for x in (cl, cr)]
        return read2
    def read():
        ok, f = c.read()
        if not ok: return None
        m = f.shape[1] // 2
        return [cv2.resize(f[:, :m], (W, H)), cv2.resize(f[:, m:], (W, H))]
    return read

def maps(p):
    return [cv2.initUndistortRectifyMap(p['K' + i], p['D' + i], p['R' + i], p['P' + i], (W, H), cv2.CV_16SC2) for i in '12']

def list_cams():
    for i in range(5):
        c = cv2.VideoCapture(i, cv2.CAP_DSHOW)
        ok, f = c.read() if c.isOpened() else (False, None)
        print(f'indeks {i}:', f'OK {f.shape[1]}x{f.shape[0]}' if ok else 'tidak ada')
        c.release()

def capture():
    os.makedirs('calib', exist_ok=True)
    for f in glob.glob('calib/[LR]*.png'): os.remove(f)
    read = open_src(); n = 0; cover = []
    print('Kedua kamera terbuka, menampilkan jendela (cek taskbar kalau tidak terlihat)...')
    win('capture', 2); cv2.setWindowProperty('capture', cv2.WND_PROP_TOPMOST, 1)
    while (p := read()) is not None:
        r = [cv2.findChessboardCorners(gray(x), BOARD, cv2.CALIB_CB_FAST_CHECK) for x in p]; d = [x[0] for x in r]; ok = all(d)
        v = np.hstack(p)
        for cl, cr in cover:
            for q in cl.reshape(-1, 2): cv2.circle(v, (int(q[0]), int(q[1])), 1, (255, 200, 0), -1)
            for q in cr.reshape(-1, 2): cv2.circle(v, (int(q[0]) + W, int(q[1])), 1, (255, 200, 0), -1)
        v = mir(v, 2)
        cv2.putText(v, f'{n}/{N_PAIRS} pasang | ' + ('SPASI=simpan' if ok else f'papan {BOARD} tdk terdeteksi (kiri={d[0]}, kanan={d[1]})') + ' | F=kunci fokus | ESC',
                    (10, 30), 0, .55, (0, 255, 0) if ok else (0, 0, 255), 2)
        cv2.imshow('capture', v); k = cv2.waitKey(1) & 255
        if k == 32:
            if ok: cv2.imwrite(f'calib/L{n:02d}.png', p[0]); cv2.imwrite(f'calib/R{n:02d}.png', p[1]); n += 1; cover.append((r[0][1], r[1][1]))
            else: print('tidak disimpan: papan catur tidak terdeteksi di kedua kamera (cek BOARD, fokus, pencahayaan)')
        if k == ord('f'):
            for c in CAPS: c.set(cv2.CAP_PROP_AUTOFOCUS, 0)
            print('fokus dikunci')
        if k == 27 or n >= N_PAIRS: break
    cv2.destroyAllWindows(); print(f'capture selesai, {n} pasang tersimpan di folder calib')

def calibrate():
    obj = np.zeros((BOARD[0] * BOARD[1], 3), np.float32)
    obj[:, :2] = np.mgrid[:BOARD[0], :BOARD[1]].T.reshape(-1, 2) * SQ
    op, pl, pr = [], [], []
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1e-3)
    for a, b in zip(sorted(glob.glob('calib/L*.png')), sorted(glob.glob('calib/R*.png'))):
        gl, gr = cv2.imread(a, 0), cv2.imread(b, 0)
        okl, cl = cv2.findChessboardCorners(gl, BOARD)
        okr, cr = cv2.findChessboardCorners(gr, BOARD)
        if okl and okr:
            op.append(obj)
            pl.append(cv2.cornerSubPix(gl, cl, (11, 11), (-1, -1), crit))
            pr.append(cv2.cornerSubPix(gr, cr, (11, 11), (-1, -1), crit))
    if len(op) < 10: raise SystemExit(f'Hanya {len(op)} pasang valid, ambil minimal 10-20.')
    s = (W, H)
    fl = cv2.CALIB_FIX_K3 | cv2.CALIB_ZERO_TANGENT_DIST
    e1, K1, D1, *_ = cv2.calibrateCamera(op, pl, s, None, None, flags=fl)
    e2, K2, D2, *_ = cv2.calibrateCamera(op, pr, s, None, None, flags=fl)
    err, K1, D1, K2, D2, R, T, *_ = cv2.stereoCalibrate(op, pl, pr, K1, D1, K2, D2, s, flags=cv2.CALIB_FIX_INTRINSIC)
    R1, R2, P1, P2, Q, *_ = cv2.stereoRectify(K1, D1, K2, D2, s, R, T, alpha=0)
    np.savez('stereo.npz', K1=K1, D1=D1, K2=K2, D2=D2, R1=R1, R2=R2, P1=P1, P2=P2, Q=Q)
    print(f'{len(op)} pasang | RMS kiri {e1:.2f}, kanan {e2:.2f}, stereo {err:.2f} px | baseline {np.linalg.norm(T):.1f} mm')

def record():
    read = open_src(); w = t0 = None; win('record', 2)
    while (p := read()) is not None:
        v = np.hstack(p); t = time.time() - t0 if t0 else None
        if t is not None and t >= DELAY:
            w = w or cv2.VideoWriter('rekam.avi', cv2.VideoWriter_fourcc(*'MJPG'), 20, (2 * W, H)); w.write(v)
        s = mir(v, 2).copy()
        txt, col = ('SPASI=mulai | F=kunci fokus | ESC=keluar', (0, 0, 255)) if t is None else \
                   (f'mulai dalam {DELAY - t:.0f}', (0, 200, 255)) if t < DELAY else (f'REC {t - DELAY:.0f}/{REC_SEC} s', (0, 0, 255))
        cv2.putText(s, txt, (10, 40), 0, .6 if t is None else 1.5, col, 2)
        cv2.imshow('record', s); k = cv2.waitKey(1) & 255
        if k == ord('f'):
            for c in CAPS: c.set(cv2.CAP_PROP_AUTOFOCUS, 0)
            print('fokus dikunci')
        if k == 32 and t is None: t0 = time.time()
        if k == 27 or (t is not None and t >= DELAY + REC_SEC): break
    if w: w.release(); print('tersimpan: rekam.avi')
    cv2.destroyAllWindows()

def rectify(video):
    m1, m2 = maps(np.load('stereo.npz')); read = open_src(video); win('rectify (s=simpan, SPASI=pause)', 2)
    while (f := read()) is not None:
        v = np.hstack([cv2.remap(f[0], *m1, cv2.INTER_LINEAR), cv2.remap(f[1], *m2, cv2.INTER_LINEAR)])
        for y in range(0, H, 30): cv2.line(v, (0, y), (2 * W, y), (0, 255, 0), 1)
        cv2.imshow('rectify (s=simpan, SPASI=pause)', mir(v, 2)); k = cv2.waitKey(1) & 255
        if k == ord('s'): cv2.imwrite('rectify.png', v)
        if k == 32: cv2.waitKey(0)
        if k == 27: break
    cv2.destroyAllWindows()

def measure(video):
    p = np.load('stereo.npz'); Q = p['Q']; m1, m2 = maps(p); read = open_src(video)
    sg = cv2.StereoSGBM_create(0, 128, 5, 200, 800, uniquenessRatio=10, speckleWindowSize=100, speckleRange=2)
    labels = list(GT); st, pts, res, msg, cur, paused = {}, [], {}, [], 0, False

    def p3(x, y):
        w = st['d'][max(y - 3, 0):y + 4, max(x - 3, 0):x + 4] / 16
        w = w[w > 0]
        if not w.size: return None
        v = Q @ [x, y, np.median(w), 1]
        return v[:3] / v[3] / 10

    def click(e, x, y, *_):
        if e != cv2.EVENT_LBUTTONDOWN or 'd' not in st: return
        pts.append((W - 1 - x if MIRROR else x, y))
        if len(pts) < 2: return
        a, b = p3(*pts[0]), p3(*pts[1]); pts.clear()
        if a is None or b is None: msg[:] = ['disparity tidak valid, klik ulang']; return
        res[labels[cur]] = (np.linalg.norm(a - b), (a[2] + b[2]) / 2)
        msg[:] = [f'{k}: {d:.1f} cm (jarak {z:.1f} cm)' for k, (d, z) in res.items()]

    win('ukur'); win('disparity'); cv2.setMouseCallback('ukur', click)
    while True:
        if not paused:
            f = read()
            if f is None: paused = True
            else:
                l = cv2.remap(f[0], *m1, cv2.INTER_LINEAR); r = cv2.remap(f[1], *m2, cv2.INTER_LINEAR)
                st['d'] = sg.compute(gray(l), gray(r)); st['l'] = l
        if 'l' not in st: break
        v = st['l'].copy()
        for q in pts: cv2.circle(v, q, 5, (0, 0, 255), -1)
        sh = mir(v).copy()
        for im in (v, sh):
            for i, t in enumerate([f'[{cur + 1}] {labels[cur]} | 1-{len(labels)} ganti | SPASI pause | C hapus | S simpan gambar | ESC selesai'] + msg):
                cv2.putText(im, t, (10, 22 + 22 * i), 0, .5, (0, 255, 0), 2)
        dm = cv2.applyColorMap(cv2.normalize(st['d'], None, 0, 255, cv2.NORM_MINMAX, cv2.CV_8U), cv2.COLORMAP_JET)
        cv2.imshow('ukur', sh); cv2.imshow('disparity', mir(dm))
        k = cv2.waitKey(1) & 255
        if k == ord('s'): cv2.imwrite('ukur.png', v); cv2.imwrite('disparity.png', dm); print('tersimpan: ukur.png, disparity.png')
        if k == 32: paused = not paused
        if k == ord('c'): pts.clear()
        if ord('1') <= k < ord('1') + len(labels): cur = k - ord('1')
        if k == 27: break
    cv2.destroyAllWindows()
    print(f'{"ukuran":<15}{"program":>9}{"asli":>8}{"error %":>9}{"jarak":>8}  (cm)')
    for k, (d, z) in res.items():
        g = GT[k]; print(f'{k:<15}{d:9.1f}{g:8.1f}{(abs(d - g) / g * 100 if g else float("nan")):9.1f}{z:8.1f}')

if __name__ == '__main__':
    MODE, VIDEO = 'rectify', 'rekam.avi'
    a = sys.argv[1:] or [MODE]
    mode, video = a[0], (a[1] if len(a) > 1 else VIDEO)
    print(f'[stereo_baru v11] mode={mode}, SBS={SBS}, kamera={CAM if SBS else (CAM_L, CAM_R)}')
    if mode == 'list': list_cams()
    elif mode == 'capture': capture()
    elif mode == 'calib': calibrate()
    elif mode == 'record': record()
    elif mode == 'rectify': rectify(video)
    elif mode == 'measure': measure(video)