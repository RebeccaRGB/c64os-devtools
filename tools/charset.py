#!/usr/bin/env python3

from PIL import Image
import c64file
import sys

def decodeCharset(content):
	image = Image.new('1', (8, len(content)))
	for y in range(len(content)):
		for x in range(8):
			p = (((content[y] >> (x ^ 7)) & 1) ^ 1)
			image.putpixel((x, y), p)
	return image

def readCharset(path):
	with open(path, 'rb') as f:
		content = f.read()
		if c64file.isC64File(content):
			content = c64file.getC64FileContent(content)
		if path.lower().endswith('.prg') or path.lower().endswith('.p00'):
			content = content[2:]
		return decodeCharset(content)

def encodeCharset(image):
	content = [0] * image.height
	if image.width != 8:
		image = image.resize((8, image.height))
	image = image.convert('1')
	for y in range(image.height):
		for x in range(8):
			if not image.getpixel((x, y)):
				content[y] |= (1 << (x ^ 7))
	return bytes(content)

def writeCharset(path, image, name=None, address=None):
	with open(path, 'wb') as f:
		if name is not None:
			f.write(c64file.createHeader(name))
		if address is not None:
			f.write(bytes([address & 0xFF, (address >> 8) & 0xFF]))
		f.write(encodeCharset(image))

def usage():
	print('Usage:')
	print('  charset.py [-e] [-n <name>] [-a <addr>] -i <input-image> -o <output-charset>')
	print('  charset.py -d -i <input-charset-file> -o <output-image-file>')
	print()
	print('  -e            Convert image file to charset file.')
	print('  -d            Convert charset file to image file.')
	print('  -n <name>     Specify native filename for C64File header.')
	print('  -a <addr>     Specify load address for PRG file (e.g. 12345 or 0xABCD).')
	print('  -i <path>     Input file.')
	print('  -o <path>     Output file.')

def main():
	enc = None
	name = None
	addr = None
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
		writeCharset(outpath, Image.open(inpath), name, addr)
	elif name is not None or addr is not None:
		usage()
	else:
		readCharset(inpath).save(outpath)

if __name__ == '__main__':
	main()
