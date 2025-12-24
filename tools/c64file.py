#!/usr/bin/env python3

import os
import re
import sys

def byteASC2PET(b):
	if (b & 0xE0) in [0x60, 0xC0]:
		b ^= 0xA0
	if (b & 0xE0) in [0x40, 0xC0]:
		if 0x01 <= (b & 0x1F) <= 0x1A:
			b ^= 0x80
	return b

def bytePET2ASC(b):
	if (b & 0xE0) in [0x60, 0xC0]:
		b ^= 0xA0
	if (b & 0xE0) in [0x40, 0x60]:
		if 0x01 <= (b & 0x1F) <= 0x1A:
			b ^= 0x20
	return b

def encodePETSCII(s):
	return bytes(byteASC2PET(b) for b in s.encode('ISO-8859-1'))

def decodePETSCII(bs):
	return bytes(bytePET2ASC(b) for b in bs).decode('ISO-8859-1')

def createHeader(s):
	b = b'C64File\x00' + encodePETSCII(s)
	p = b'\x00' * (0x1A - len(b))
	return b + p

def isC64File(bs):
	return (bs[0:8] == b'C64File\x00')

def getC64FileName(bs):
	i = 8
	while i < 24 and bs[i]:
		i += 1
	return decodePETSCII(bs[8:i])

def getC64FileContent(bs):
	return bs[0x1A:]

def writeC64File(name, inpath, outpath, textMode=False):
	with open(outpath, 'wb') as outf:
		outf.write(createHeader(name))
		with open(inpath, 'rb') as inf:
			content = inf.read()
			if textMode:
				content = re.sub(b'\r\n|\r|\n', b'\r', content)
				content = bytes(byteASC2PET(b) for b in content)
			outf.write(content)

extensionMap = {
	'.prg': '.prg', '.p00': '.prg',
	'.seq': '.seq', '.s00': '.seq',
	'.rel': '.rel', '.r00': '.rel',
	'.usr': '.usr', '.u00': '.usr'
}

def readC64File(inpath, textMode=False):
	name = os.path.basename(inpath)
	root, ext = os.path.splitext(name)
	with open(inpath, 'rb') as f:
		content = f.read()
		if isC64File(content):
			root = getC64FileName(content)
			if ext.lower() in extensionMap:
				ext = extensionMap[ext.lower()]
			else:
				ext = '.prg'
			name = root + ext
			content = getC64FileContent(content)
		elif ext.lower() in extensionMap:
			ext = extensionMap[ext.lower()]
			name = root + ext
		else:
			root = name
			ext = '.prg'
			name = root + ext
		if textMode:
			content = bytes(bytePET2ASC(b) for b in content)
			content = content.replace(b'\r', os.linesep.encode('ISO-8859-1'))
		return name, root, ext, content

def usage():
	print('Usage:')
	print('  c64file.py [-e] [-t] -n <name> -i <input> -o <output>')
	print('  c64file.py -d [-t] -i <input> -o <output>')
	print()
	print('Options:')
	print('  -e            Convert raw file to C64File.')
	print('  -d            Convert C64File to raw file.')
	print('  -t            Convert contents of file between ASCII and PETSCII.')
	print('  -n <name>     Specify native filename for C64File header.')
	print('  -i <path>     Input file.')
	print('  -o <path>     Output file.')

def main():
	enc = None
	txt = False
	name = None
	inpath = None
	outpath = None
	args = sys.argv[1:]
	while args:
		arg = args.pop(0)
		if arg == '-e' and enc is None:
			enc = True
		elif arg == '-d' and enc is None:
			enc = False
		elif arg == '-t' and txt is False:
			txt = True
		elif arg == '-n' and args and name is None:
			name = args.pop(0)
		elif arg == '-i' and args and inpath is None:
			inpath = args.pop(0)
		elif arg == '-o' and args and outpath is None:
			outpath = args.pop(0)
		else:
			usage()
			return
	if enc is None or enc is True:
		if name is None or inpath is None or outpath is None:
			usage()
		else:
			writeC64File(name, inpath, outpath, textMode=txt)
	else:
		if name is not None or inpath is None or outpath is None:
			usage()
		else:
			name, root, ext, content = readC64File(inpath, textMode=txt)
			with open(outpath, 'wb') as f:
				f.write(content)

if __name__ == '__main__':
	main()
