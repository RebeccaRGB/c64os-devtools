#!/usr/bin/env python3

import c64file
import os
import sys

def pclinkcp(srcfile, dstdir):
	if os.path.isdir(srcfile):
		dstchild = os.path.join(dstdir, os.path.basename(srcfile))
		if not os.path.isdir(dstchild):
			os.mkdir(dstchild)
		for child in os.listdir(srcfile):
			srcchild = os.path.join(srcfile, child)
			pclinkcp(srcchild, dstchild)
	else:
		name, root, ext, content = c64file.readC64File(srcfile)
		dstpath = os.path.join(dstdir, name)
		with open(dstpath, 'wb') as f:
			f.write(content)

def usage():
	print('Usage:')
	print('  pclinkcp.py <source-file> [<source-file> [...]] <destination-dir>')

def main():
	args = sys.argv[1:]
	if len(args) < 2:
		usage()
	else:
		dstdir = args.pop()
		while args:
			srcfile = args.pop(0)
			pclinkcp(srcfile, dstdir)

if __name__ == '__main__':
	main()
