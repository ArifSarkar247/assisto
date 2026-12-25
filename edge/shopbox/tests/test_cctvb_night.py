"""cctv-b: night pre-processing option "blur_clahe" (3 x 3 box blur, then
CLAHE) — same integer maths as the phone (GuardBoxChannel.kt). Measured, NOT
the shipped NIGHT_PRE: it missed the person of a real IR night clip (c04)."""
import numpy as np

from shopbox import night


def test_box_blur3_is_the_integer_replicate_edge_mean():
    img = np.array([[0, 9, 18], [27, 36, 45], [54, 63, 72]], np.uint8)[..., None].repeat(3, 2)
    out = night.box_blur3(img)
    # centre: mean of all 9 = 36; corner (0,0): edge-replicated neighbourhood
    assert out[1, 1, 0] == 36
    corner = [0, 0, 9, 0, 0, 9, 27, 27, 36]
    assert out[0, 0, 0] == (sum(corner) + 4) // 9
    assert (out[..., 0] == out[..., 2]).all()


def test_blur_clahe_lifts_a_dark_frame_and_quiets_noise_but_is_not_shipped():
    assert night.NIGHT_PRE == "clahe"
    rng = np.random.default_rng(3)
    g = np.clip(rng.normal(14, 6, (240, 320)), 0, 255).astype(np.uint8)   # dark + noise
    g[80:160, 120:200] += 20                                             # a dim figure
    frame = np.repeat(g[..., None], 3, axis=2)
    a = night.enhance(night.fit_side(frame), "blur_clahe")
    b = night.enhance(night.fit_side(frame), "clahe")
    assert a.shape == frame.shape and a.dtype == np.uint8
    assert a.mean() > frame.mean() + 10
    assert (a[..., 0] == a[..., 2]).all()                                # grey stays grey
    bg = (slice(0, 60), slice(0, 100))
    assert a[bg][..., 0].std() < b[bg][..., 0].std()                     # less noise
    img, is_n = night.model_input(frame)
    assert is_n and img.shape == frame.shape
