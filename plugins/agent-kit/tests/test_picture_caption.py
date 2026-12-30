"""Checks of hooks/picture-caption.py wrapping (docs/tech/hooks.md, "Picture caption"). Run: python tests/test_picture_caption.py"""
import importlib.util
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('pc', os.path.join(HERE, '..', 'hooks', 'picture-caption.py'))
pc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pc)
CAP = ('1. Картка «Сир» у списку: назва, ціна і кнопка видно повністю\n'
       '<u>Так виглядає один пункт на вузькому екрані - текст не обрізано, кнопка поруч.</u>')


def test_description_flag():
    assert [d for _, d in pc.caption_lines(CAP)] == ['title', 'desc']


def test_phrases_kept_whole():
    m = ImageDraw.Draw(Image.new('RGB', (10, 10)))
    rows, cut = pc.wrap_line(m, 'Перше речення. Друге речення тут - і третя частина.', pc.load_font(20), 260)
    assert not cut and rows[0] == 'Перше речення.', rows


def test_narrow_picture_stamps(tmp=os.path.join(HERE, '_tmp.png')):
    Image.new('RGB', (380, 128), (200, 200, 200)).save(tmp)
    try:
        out = pc.stamp(tmp, pc.caption_lines(CAP))
        assert Image.open(out).size[0] >= 380
    finally:
        os.remove(tmp)


if __name__ == '__main__':
    for name, f in list(globals().items()):
        if name.startswith('test_'):
            f()
    print('ok')
