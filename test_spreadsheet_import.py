import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from spreadsheet_import import convert, publish
from watchlist import load_csv

ROOT = Path(__file__).resolve().parent


class Spreadsheet(unittest.TestCase):
    def parse(self, rows):
        return convert(io.StringIO('Note,Product,Copies,Variant\n' + rows), 'product', 'Copies', 'Variant')

    def test_example_round_trip(self):
        with patch('socket.getaddrinfo', side_effect=AssertionError), (ROOT / 'spreadsheet-example.csv').open() as f:
            text, summary = convert(f, ' product ', 'COPIES', 'Variant')
        self.assertEqual(summary['copies'], 14)
        self.assertEqual(summary['productLinks'], 2)
        self.assertEqual(summary['inventoryCallsBeforeRetries'], 1)
        self.assertEqual(summary['mergedRows'], 1)
        self.assertEqual(load_csv(io.StringIO(text)), {
            (517045, 'holofoil'): (3, 'Holofoil'), (630870, 'normal'): (2, 'Normal'),
            (551458, 'normal'): (8, 'Normal'), (543928, 'cold foil'): (1, 'Cold Foil')})

    def test_ignore_notes_and_link_filters_keep_finishes(self):
        text, report = self.parse('"private, note",https://tcgplayer.com/product/516268?ref=secret,2,Normal\n'
                                  'hidden,516268,1,Reverse Holofoil\nother,516268,3, normal \n')
        self.assertEqual(text, 'tcgplayer_id,quantity,printing\n516268,5,Normal\n516268,1,Reverse Holofoil\n')
        self.assertEqual((report['products'], report['lines'], report['copies']), (1, 2, 6))
        self.assertNotIn('secret', json.dumps(report))

    def test_invalid_rows_do_not_leak_values(self):
        rows = ['secret,https://example.org/product/12,2,Foil', 'secret,15,-1,Foil',
                'secret,16,0,Normal', 'secret,17,1,=secret', 'secret,18,3,',
                'secret,19', 'secret,1.2E+5,1,Foil', 'secret,1,2,@secret']
        with self.assertRaisesRegex(ValueError, '8 invalid row') as error:
            self.parse('\n'.join(rows))
        self.assertNotIn('secret', str(error.exception))
        self.assertIn('line 9', str(error.exception))
        with self.assertRaisesRegex(ValueError, 'combined quantity'):
            self.parse('x,1,1000000,Foil\nx,1,1,foil')

    def test_reject_ambiguous_columns(self):
        for header, product, qty in [('A,a', 'A', None), ('SKU ID', 'SKU ID', None),
                                     ('A,B', 'C', None), ('ID', 'ID', 'id'), ('A', '', None)]:
            with self.assertRaises(ValueError):
                convert(io.StringIO(header+'\n1\n'), product, qty, None)

    def test_batch_boundary_and_explicit_defaults(self):
        for n, expected in [(100, 1), (101, 3), (201, 4)]:
            source = io.StringIO('ID\n' + '\n'.join(str(i+1) for i in range(n)))
            text, report = convert(source, 'ID', None, None)
            self.assertEqual(report['inventoryCallsBeforeRetries'], expected)
            self.assertEqual(load_csv(io.StringIO(text))[(1, '')], (1, ''))

    def test_check_then_save_outside_checkout(self):
        with tempfile.TemporaryDirectory() as folder:
            dst = Path(folder) / 'prepared.csv'
            src = Path(folder) / 'source.csv'
            src.write_text('ID\n123\n', encoding='utf-8-sig')
            command = [sys.executable, '-B', str(ROOT/'spreadsheet_import.py'), str(src),
                       '--product', 'ID', '--one-each', '--headline']
            check = subprocess.run(command, cwd=folder, capture_output=True, check=True)
            self.assertFalse(json.loads(check.stdout)['written'])
            self.assertFalse(dst.exists())
            subprocess.run(command + ['-o', str(dst)], cwd=folder, capture_output=True, check=True)
            with self.assertRaises(FileExistsError):
                publish('no', dst)
            self.assertEqual(dst.read_text(), 'tcgplayer_id,quantity,printing\n123,1,\n')
            src.write_text('ID\n123\nprivate\n')
            rejected = subprocess.run(command + ['-o','bad.csv'], cwd=folder, capture_output=True)
            self.assertEqual(rejected.returncode, 1)
            self.assertNotIn(b'private', rejected.stderr)
            self.assertFalse((Path(folder)/'bad.csv').exists())
