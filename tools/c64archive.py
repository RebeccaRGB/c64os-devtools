#!/usr/bin/env python3

import c64file
import datetime
import os
import sys
import zlib

# Archive Types
GENERAL = 0
RESTORE = 1
INSTALL = 2

ARCHIVE_TYPE_MAP = {
	GENERAL: 'GENERAL',
	RESTORE: 'RESTORE',
	INSTALL: 'INSTALL'
}

MAGIC = 'C64Archive'

# File Types
DIR = 0x44
PRG = 0x50
REL = 0x52
SEQ = 0x53
USR = 0x55

FILE_TYPE_MAP = {
	DIR: 'DIR',
	PRG: 'PRG',
	REL: 'REL',
	SEQ: 'SEQ',
	USR: 'USR'
}

FILE_EXT_MAP = {
	'.dir': DIR, '.d00': DIR,
	'.prg': PRG, '.p00': PRG,
	'.rel': REL, '.r00': REL,
	'.seq': SEQ, '.s00': SEQ,
	'.usr': USR, '.u00': USR
}

# Compression Types
NONE = 0
RLE = 1
LZ = 2

COMPRESSION_TYPE_MAP = {
	NONE: 'NONE',
	RLE: 'RLE',
	LZ: 'LZ'
}

def readArchiveHeader(car):
	type = car.read(1)[0]
	if type not in ARCHIVE_TYPE_MAP:
		raise ValueError('Archive type: %d' % type)
	magic = c64file.decodePETSCII(car.read(10))
	if magic != MAGIC:
		raise ValueError('Archive magic: %s' % magic)
	version = car.read(1)[0]
	if version < 1 or version > 3:
		raise ValueError('Archive version: %d' % version)
	date = car.read(5)
	date = datetime.datetime(1900 + date[0], date[1], date[2], date[3], date[4])
	if version < 2:
		note = ''
	else:
		note = car.read(31)
		noteLength = 0
		while noteLength < 31 and note[noteLength]:
			noteLength += 1
		note = c64file.decodePETSCII(note[0:noteLength])
	return type, magic, version, date, note

def writeArchiveHeader(car, type=GENERAL, version=3, date=None, note=''):
	if type not in ARCHIVE_TYPE_MAP:
		raise ValueError('Archive type: %d' % type)
	if version < 1 or version > 3:
		raise ValueError('Archive version: %d' % version)
	if date is None:
		date = datetime.datetime.now()
	car.write(bytes([type]))
	car.write(c64file.encodePETSCII(MAGIC))
	car.write(bytes([version]))
	car.write(bytes([date.year - 1900, date.month, date.day, date.hour, date.minute]))
	if version >= 2:
		note = c64file.encodePETSCII(note)
		if len(note) > 30:
			note = note[0:30]
		note += b'\x00' * (31 - len(note))
		car.write(note)

def readFileHeader(car):
	type = car.read(1)[0]
	if type not in FILE_TYPE_MAP:
		raise ValueError('File type: %02X' % type)
	lock = (car.read(1)[0] != 0)
	size = car.read(3)
	size = size[0] | (size[1] << 8) | (size[2] << 16)
	name = car.read(16)
	nameLength = 16
	while nameLength > 0 and name[nameLength - 1] == 0xA0:
		nameLength -= 1
	name = c64file.decodePETSCII(name[0:nameLength])
	comp = car.read(1)[0]
	if comp not in COMPRESSION_TYPE_MAP:
		raise ValueError('File compression: %d' % comp)
	return type, lock, size, name, comp

def writeFileHeader(car, type, size, name, lock=False, comp=NONE):
	if type not in FILE_TYPE_MAP:
		raise ValueError('File type: %02X' % type)
	if comp not in COMPRESSION_TYPE_MAP:
		raise ValueError('File compression: %d' % comp)
	car.write(bytes([type]))
	car.write(bytes([1 if lock else 0]))
	car.write(bytes([size & 0xFF, (size >> 8) & 0xFF, size >> 16]))
	name = c64file.encodePETSCII(name)
	if len(name) > 16:
		name = name[0:16]
	name += b'\xA0' * (16 - len(name))
	car.write(name)
	car.write(bytes([comp]))

def skipFile(car):
	type, lock, size, name, comp = readFileHeader(car)
	if type == DIR:
		for i in range(size):
			skipFile(car)
	else:
		car.read(size)

def listFile(car, prefix='', recursive=True):
	type, lock, size, name, comp = readFileHeader(car)
	print('%s%d "%s" %s%s' % (prefix, size, name, FILE_TYPE_MAP[type], '<' if lock else ''))
	if type == DIR:
		if recursive:
			if isinstance(recursive, str):
				prefix += recursive
			for i in range(size):
				listFile(car, prefix, recursive)
		else:
			for i in range(size):
				skipFile(car)
	else:
		car.read(size)

def extractFile(car, destdir, raw=False, recursive=True):
	type, lock, size, name, comp = readFileHeader(car)
	if type == DIR:
		destpath = os.path.join(destdir, name)
		if not os.path.isdir(destpath):
			os.mkdir(destpath)
		if recursive:
			for i in range(size):
				extractFile(car, destpath, raw, recursive)
		else:
			for i in range(size):
				skipFile(car)
	elif raw:
		filename = '%s.%s' % (name, FILE_TYPE_MAP[type].lower())
		destpath = os.path.join(destdir, filename)
		with open(destpath, 'wb') as f:
			f.write(car.read(size))
	else:
		filename = '%s.%s00' % (name, FILE_TYPE_MAP[type][0])
		destpath = os.path.join(destdir, filename)
		with open(destpath, 'wb') as f:
			f.write(c64file.createHeader(name))
			f.write(car.read(size))

def __addFileInfo(srcpath):
	if os.path.isdir(srcpath):
		name = os.path.basename(srcpath)
		root, ext = os.path.splitext(name)
		return (DIR, ext, name, srcpath)
	else:
		name, root, ext, content = c64file.readC64File(srcpath)
		root2, ext2 = os.path.splitext(root)
		return (FILE_EXT_MAP[ext], ext2, root, content)

def __addFile(car, info, includeTypes, excludeTypes, includeExtensions, excludeExtensions, lock, comp):
	type, ext, name, content = info
	if type == DIR:
		info = [__addFileInfo(os.path.join(content, child)) for child in sorted(os.listdir(content))]
		filteredInfo = [i for i in info if (
			((not includeTypes) or (i[0] in includeTypes)) and
			((not excludeTypes) or (i[0] not in excludeTypes)) and
			((not i[1]) or (not includeExtensions) or (i[1].lower() in includeExtensions)) and
			((not i[1]) or (not excludeExtensions) or (i[1].lower() not in excludeExtensions))
		)]
		writeFileHeader(car, type, len(filteredInfo), name, lock, NONE)
		for info in filteredInfo:
			__addFile(car, info, includeTypes, excludeTypes, includeExtensions, excludeExtensions, lock, comp)
	else:
		writeFileHeader(car, type, len(content), name, lock, comp)
		car.write(content)

def addFile(car, srcpath, includeTypes=None, excludeTypes=None, includeExtensions=None, excludeExtensions=None, lock=False, comp=NONE):
	__addFile(car, __addFileInfo(srcpath), includeTypes, excludeTypes, includeExtensions, excludeExtensions, lock, comp)

def verifyArchive(path):
	with open(path, 'rb') as car:
		if car.read(8) == b'C64File\x00':
			car.read(18)
			start = car.tell()
		else:
			car.seek(0)
			start = 0
		type, magic, version, date, note = readArchiveHeader(car)
		skipFile(car)
		length = car.tell() - start
		if version > 2:
			chksum = car.read(4)
			chksum = chksum[0] | (chksum[1] << 8) | (chksum[2] << 16) | (chksum[3] << 24)
		car.seek(start)
		actual = zlib.crc32(car.read(length))
		if version > 2:
			status = ('OK' if chksum == actual else 'NG')
			print('CRC32: Expected: %08X Actual: %08X %s' % (chksum, actual, status))
		else:
			print('CRC32: %08X' % actual)

def listArchive(path, prefix='\t'):
	with open(path, 'rb') as car:
		if car.read(8) == b'C64File\x00':
			car.read(18)
			start = car.tell()
		else:
			car.seek(0)
			start = 0
		type, magic, version, date, note = readArchiveHeader(car)
		print('%s "%s" %s' % (date.strftime('%Y-%m-%d %H:%M'), note, ARCHIVE_TYPE_MAP[type]))
		listFile(car, prefix=prefix, recursive=prefix)
		if version > 2:
			length = car.tell() - start
			chksum = car.read(4)
			chksum = chksum[0] | (chksum[1] << 8) | (chksum[2] << 16) | (chksum[3] << 24)
			car.seek(start)
			actual = zlib.crc32(car.read(length))
			status = ('OK' if chksum == actual else 'NG')
			print('CRC32: Expected: %08X Actual: %08X %s' % (chksum, actual, status))

def extractArchive(path, destdir, raw=False):
	with open(path, 'rb') as car:
		if car.read(8) == b'C64File\x00':
			car.read(18)
			start = car.tell()
		else:
			car.seek(0)
			start = 0
		type, magic, version, date, note = readArchiveHeader(car)
		extractFile(car, destdir, raw=raw, recursive=True)
		if version > 2:
			length = car.tell() - start
			chksum = car.read(4)
			chksum = chksum[0] | (chksum[1] << 8) | (chksum[2] << 16) | (chksum[3] << 24)
			car.seek(start)
			actual = zlib.crc32(car.read(length))
			status = ('OK' if chksum == actual else 'NG')
			print('CRC32: Expected: %08X Actual: %08X %s' % (chksum, actual, status))

def createArchive(
	inpath, outpath,
	type=GENERAL, version=3, date=None, note='',
	includeTypes=None, excludeTypes=None,
	includeExtensions=None, excludeExtensions=None,
	lock=False, comp=NONE
):
	with open(outpath, 'wb+') as car:
		writeArchiveHeader(car, type, version, date, note)
		addFile(car, inpath, includeTypes, excludeTypes, includeExtensions, excludeExtensions, lock, comp)
		if version > 2:
			length = car.tell()
			car.seek(0)
			crc = zlib.crc32(car.read(length))
			car.write(bytes([crc & 0xFF, (crc >> 8) & 0xFF, (crc >> 16) & 0xFF, (crc >> 24) & 0xFF]))
			print('CRC32: %08X' % crc)

VERIFY = 1
LIST = 2
EXTRACT = 3
CREATE = 4

def usage():
	print('Usage:')
	print('  c64archive.py (-v|-l) ([-i] <input-car-file>)')
	print('  c64archive.py -d [-r] ([-i] <input-car-file>) [-o <output-directory>]')
	print('  c64archive.py (-c|-e) [-R|-I] [-1|-2|-3] [-n <note>] [(-t|-T) <types>] \\')
	print('                [(-x|-X) <extensions>] ([-i] <input-path>) -o <output-car>')
	print('Options:')
	print('  -v            Validate and/or calculate CRC32 checksum.')
	print('  -l ("ell")    Print list of files contained in archive.')
	print('  -d            Extract all files from archive into output directory.')
	print('  -r            Extract to .prg/.seq files instead of .P00/.S00 files.')
	print('  -c, -e        Create new archive from input file or directory.')
	print('  -R            Create a "restore"-type archive.')
	print('  -I ("eye")    Create an "install"-type archive.')
	print('  -1 ("one")    Create a version 1 archive (no note, no checksum).')
	print('  -2, -C        Create a version 2 archive (no checksum).')
	print('  -3            Create a version 3 archive (default).')
	print('  -n <note>     Add a note to a version 2 or later archive.')
	print('  -t <types>    Include only the specified types (e.g. "prg,seq,dir").')
	print('  -T <types>    Exclude the specified types (e.g. "rel,usr").')
	print('  -x <exts>     Include only the specified extensions (e.g. "o,m,t").')
	print('  -X <exts>     Exclude the specified extensions (e.g. "a,l,xl,i").')
	print('  -i <path>     Input path.')
	print('  -o <path>     Output path.')

def main():
	mode = None
	inpath = None
	outpath = None
	raw = False
	defs = True
	type = GENERAL
	version = None
	note = None
	includeTypes = None
	excludeTypes = None
	includeExtensions = None
	excludeExtensions = None
	args = sys.argv[1:]
	while args:
		arg = args.pop(0)
		if arg == '-v' and mode is None:
			mode = VERIFY
		elif arg == '-l' and mode is None:
			mode = LIST
		elif arg == '-d' and mode is None:
			mode = EXTRACT
		elif (arg == '-c' or arg == '-e') and mode is None:
			mode = CREATE
		elif arg == '-i' and args and inpath is None:
			inpath = args.pop(0)
		elif arg == '-o' and args and outpath is None:
			outpath = args.pop(0)
		elif arg == '-r' and raw is False:
			raw = True
		elif arg == '-R' and type == GENERAL:
			defs = False
			type = RESTORE
		elif arg == '-I' and type == GENERAL:
			defs = False
			type = INSTALL
		elif arg == '-1' and version is None:
			defs = False
			version = 1
		elif (arg == '-2' or arg == '-C') and version is None:
			defs = False
			version = 2
		elif arg == '-3' and version is None:
			defs = False
			version = 3
		elif arg == '-n' and args and note is None:
			defs = False
			note = args.pop(0)
		elif arg == '-t' and args and includeTypes is None and excludeTypes is None:
			defs = False
			includeTypes = [FILE_EXT_MAP['.' + t.strip().lower()] for t in args.pop(0).split(',')]
		elif arg == '-T' and args and includeTypes is None and excludeTypes is None:
			defs = False
			excludeTypes = [FILE_EXT_MAP['.' + t.strip().lower()] for t in args.pop(0).split(',')]
		elif arg == '-x' and args and includeExtensions is None and excludeExtensions is None:
			defs = False
			includeExtensions = [('.' + x.strip().lower()) for x in args.pop(0).split(',')]
		elif arg == '-X' and args and includeExtensions is None and excludeExtensions is None:
			defs = False
			excludeExtensions = [('.' + x.strip().lower()) for x in args.pop(0).split(',')]
		elif inpath is None:
			inpath = arg
		else:
			usage()
			return
	if mode == VERIFY and inpath is not None and outpath is None and raw is False and defs is True:
		verifyArchive(inpath)
	elif mode == LIST and inpath is not None and outpath is None and raw is False and defs is True:
		listArchive(inpath)
	elif mode == EXTRACT and inpath is not None and defs is True:
		extractArchive(inpath, (outpath if outpath is not None else '.'), raw)
	elif mode == CREATE and inpath is not None and outpath is not None:
		createArchive(
			inpath, outpath, type=type, version=(version if version is not None else 3),
			date=datetime.datetime.now(), note=(note if note is not None else ''),
			includeTypes=includeTypes, excludeTypes=excludeTypes,
			includeExtensions=includeExtensions, excludeExtensions=excludeExtensions
		)
	else:
		usage()

if __name__ == '__main__':
	main()
