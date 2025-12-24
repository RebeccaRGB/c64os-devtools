#!/usr/bin/env python3

from PIL import Image
import c64file
import sys

def decodeIcon(content, cols=3, rows=3):
	image = Image.new('1', (cols * 8, rows * 8))
	for cy in range(rows):
		for cx in range(cols):
			for by in range(8):
				iy = cy * 8 + by
				i = cy * cols * 8 + cx * 8 + by
				for bx in range(8):
					ix = cx * 8 + bx
					p = (((content[i] >> (bx ^ 7)) & 1) ^ 1)
					image.putpixel((ix, iy), p)
	return image

def readIcon(path, cols=3, rows=3):
	with open(path, 'rb') as f:
		content = f.read()
		if c64file.isC64File(content):
			content = c64file.getC64FileContent(content)
		if path.lower().endswith('.prg') or path.lower().endswith('.p00'):
			content = content[2:]
		return decodeIcon(content, cols=cols, rows=rows)

def encodeIcon(image, cols=3, rows=3):
	content = [0] * (cols * rows * 8)
	if image.width != (cols * 8) or image.height != (rows * 8):
		image = image.resize((cols * 8, rows * 8))
	image = image.convert('1')
	for cy in range(rows):
		for cx in range(cols):
			for by in range(8):
				iy = cy * 8 + by
				i = cy * cols * 8 + cx * 8 + by
				for bx in range(8):
					ix = cx * 8 + bx
					if not image.getpixel((ix, iy)):
						content[i] |= (1 << (bx ^ 7))
	return bytes(content)

def writeIcon(path, image, name=None, address=None, cols=3, rows=3):
	with open(path, 'wb') as f:
		if name is not None:
			f.write(c64file.createHeader(name))
		if address is not None:
			f.write(bytes([address & 0xFF, (address >> 8) & 0xFF]))
		f.write(encodeIcon(image, cols=cols, rows=rows))

def usage():
	print('Usage:')
	print('  py3i.py [-e] [-n <name>] [-a <addr>] -i <input-image> -o <output-icon>')
	print('  py3i.py -d -i <input-icon-file> -o <output-image-file>')
	print()
	print('Options:')
	print('  -e            Convert image file to 3icon file.')
	print('  -d            Convert 3icon file to image file.')
	print('  -n <name>     Specify native filename for C64File header.')
	print('  -a <addr>     Specify load address for PRG file (e.g. 12345 or 0xABCD).')
	print('  -c <width>    Specify icon width in character cells (default 3).')
	print('  -r <height>   Specify icon height in character cells (default 3).')
	print('  -i <path>     Input file.')
	print('  -o <path>     Output file.')

def main():
	enc = None
	name = None
	addr = None
	cols = None
	rows = None
	inpath = None
	outpath = None
	args = sys.argv[1:]
	while args:
		arg = args.pop(0)
		if arg == '-e' and enc is None:
			enc = True
		elif arg == '-d' and enc is None:
			enc = False
		elif arg == '-n' and args and name is None:
			name = args.pop(0)
		elif arg == '-a' and args and addr is None:
			addr = int(args.pop(0), 0)
		elif arg == '-c' and args and cols is None:
			cols = int(args.pop(0))
		elif arg == '-r' and args and rows is None:
			rows = int(args.pop(0))
		elif arg == '-i' and args and inpath is None:
			inpath = args.pop(0)
		elif arg == '-o' and args and outpath is None:
			outpath = args.pop(0)
		else:
			usage()
			return
	if inpath is None or outpath is None:
		usage()
	elif enc is None or enc is True:
		writeIcon(
			outpath, Image.open(inpath), name=name, address=addr,
			cols=(cols if cols is not None else rows if rows is not None else 3),
			rows=(rows if rows is not None else cols if cols is not None else 3)
		)
	elif name is not None or addr is not None:
		usage()
	else:
		readIcon(
			inpath,
			cols=(cols if cols is not None else rows if rows is not None else 3),
			rows=(rows if rows is not None else cols if cols is not None else 3)
		).save(outpath)

if __name__ == '__main__':
	main()
