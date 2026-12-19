#!/usr/bin/env python3
"""deb-extract stays inside its output directory even for hostile tar members."""
import importlib.util
import io
import os
from pathlib import Path
import shutil
import sys
import tarfile
import tempfile
import types
import unittest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('rtbuild', HERE / 'lib' / 'rtbuild.py')
rt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rt)


def ar_member(name, body):
    header = f'{name:<16}{0:<12}{0:<6}{0:<6}{0o644:<8o}{len(body):<10}'.encode() + b'`\n'
    assert len(header) == 60, len(header)
    return header + body + (b'\n' if len(body) & 1 else b'')


def deb_bytes(members):
    """members: list of (kind, name, payload) where kind is file, dir or symlink."""
    tar = io.BytesIO()
    with tarfile.open(fileobj=tar, mode='w') as tf:
        for kind, name, payload in members:
            info = tarfile.TarInfo(name)
            info.mode = 0o755 if kind == 'dir' else 0o644
            if kind == 'file':
                data = payload if isinstance(payload, bytes) else payload.encode()
                info.size = len(data)
                tf.addfile(info, io.BytesIO(data))
            elif kind == 'dir':
                info.type = tarfile.DIRTYPE
                info.size = 0
                tf.addfile(info)
            elif kind == 'symlink':
                info.type = tarfile.SYMTYPE
                info.linkname = payload
                info.size = 0
                tf.addfile(info)
            else:
                raise AssertionError(kind)
    return (b'!<arch>\n' + ar_member('debian-binary', b'2.0\n')
            + ar_member('control.tar', b'') + ar_member('data.tar', tar.getvalue()))


class DebExtractTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='deb-extract-'))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.deb = self.root / 'test.deb'
        self.out = self.root / 'out'

    def extract(self, members):
        self.deb.write_bytes(deb_bytes(members))
        return rt.cmd_deb_extract(types.SimpleNamespace(deb=str(self.deb), outdir=str(self.out)))

    def test_extracts_regular_files_and_internal_symlinks(self):
        self.extract([
            ('dir', './', None),
            ('dir', 'usr/bin', None),
            ('file', 'usr/bin/tool', 'hello'),
            ('symlink', 'bin', 'usr/bin'),
        ])
        self.assertEqual((self.out / 'usr/bin/tool').read_text(), 'hello')
        self.assertEqual(os.readlink(self.out / 'bin'), 'usr/bin')
        self.assertEqual((self.out / 'bin/tool').read_text(), 'hello')
        self.assertEqual((self.out / 'usr/bin/tool').stat().st_mode & 0o777, 0o644)

    def test_rejects_member_names_outside_the_output_dir(self):
        for name in ('../evil', 'a/../../evil', '/evil', '..\\evil'):
            with self.subTest(name=name):
                with self.assertRaises(SystemExit):
                    self.extract([('file', name, 'nope')])
                self.assertFalse((self.root / 'evil').exists())

    def test_rejects_absolute_and_escaping_symlinks_before_writing_through_them(self):
        outside = self.root / 'outside'
        outside.mkdir()
        for link in (str(outside), '../../outside'):
            with self.subTest(link=link):
                shutil.rmtree(self.out, ignore_errors=True)
                with self.assertRaises(SystemExit):
                    self.extract([
                        ('symlink', 'usr/lib', link),
                        ('file', 'usr/lib/pwned', 'nope'),
                    ])
                self.assertFalse((outside / 'pwned').exists())

    def test_rejects_writing_through_a_pre_existing_symlinked_directory(self):
        outside = self.root / 'outside'
        outside.mkdir()
        self.out.mkdir()
        os.symlink(outside, self.out / 'usr')
        with self.assertRaises(SystemExit):
            self.extract([('file', 'usr/pwned', 'nope')])
        self.assertFalse((outside / 'pwned').exists())

    def test_rejects_symlink_to_existing_internal_escape_chain(self):
        outside = self.root / 'outside'
        outside.mkdir()
        self.out.mkdir()
        os.symlink(outside, self.out / 'escape')
        with self.assertRaises(SystemExit):
            self.extract([('symlink', 'usr', 'escape')])


if __name__ == '__main__':
    unittest.main()
