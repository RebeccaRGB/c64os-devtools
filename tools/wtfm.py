#!/usr/bin/env python3

import c64file
import os
import re
import sys

def write1(outpath, filename, content):
	while content and not content[-1]:
		content.pop()
	content.append(b'')
	content.append(b'')
	with open(os.path.join(outpath, filename + '.S00'), 'wb') as outf:
		outf.write(c64file.createHeader(filename))
		outf.write(b'\r'.join(bytes(c64file.byteASC2PET(b) for b in line) for line in content))

def wtfm(inpath, outpath):
	toc = []
	topics = {}
	with open(inpath, 'rb') as inf:
		content = inf.read()
		lines = re.split(b'\r\n|\r|\n', content)
		topic = None
		for line in lines:
			if line.startswith(b'#'):
				topic = line[1:].strip()
				if topic == b'' or topic == b'*':
					topic = None
					toc.append(b'')
				else:
					toc.append(topic)
					topics[topic] = [b'\xF6\xF1' + topic]
			elif topic is None:
				if line.strip():
					raise ValueError('Content before topic header: ' + line.decode('ISO-8859-1'))
			else:
				topics[topic].append(line)
	if not os.path.isdir(outpath):
		os.mkdir(outpath)
	write1(outpath, 'toc.t', toc)
	for topic in topics:
		write1(outpath, topic.decode('ISO-8859-1'), topics[topic])

def usage():
	print('Usage:')
	print('  wtfm.py ([-i] <input-text-file>) [-o <output-help-directory>]')

def main():
	inpath = None
	outpath = None
	args = sys.argv[1:]
	while args:
		arg = args.pop(0)
		if arg == '-o' and args and outpath is None:
			outpath = args.pop(0)
		elif arg == '-i' and args and inpath is None:
			inpath = args.pop(0)
		elif inpath is None:
			inpath = arg
		else:
			usage()
			return
	if inpath is None:
		usage()
	elif outpath is None:
		wtfm(inpath, 'help')
	else:
		wtfm(inpath, outpath)

if __name__ == '__main__':
	main()
