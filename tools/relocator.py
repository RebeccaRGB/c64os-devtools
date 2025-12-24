#!/usr/bin/env python3

import sys

def byteHistogram(path):
	with open(path, 'rb') as f:
		content = f.read()
		length = len(content)
		histogram = {i: content.count(i) for i in range(256)}
		return length, histogram

def formatHistogram(histogram):
	h = ['%02X: %d' % (i, histogram[i] if i in histogram else 0) for i in range(256)]
	return '\n'.join('\t'.join(h[j] for j in range(i, 256, 32)) for i in range(32))

def freeRanges(histogram, l):
	v = [i for i in range(256) if not (i in histogram and histogram[i])]
	return [v[i:i+l] for i in range(0,len(v)+1-l) if v[i+l-1] == v[i]+l-1]

def formatRanges(ranges):
	h = [','.join('%02X' % i for i in j) for j in ranges]
	n = max(1, 10 // ((len(h[0]) + 8) >> 3))
	return '\n'.join('\t'.join(h[j:j+n]) for j in range(0, len(h), n))

def printHelp():
	print('Usage:')
	print('  relocator.py [options] <filename> [<filename> [...]]')
	print()
	print('Options:')
	print('  -h            Print a histogram of all byte values.')
	print('  -b            Print all unused individual byte values.')
	print('  -n <count>    Print all unused ranges of <count> byte values.')
	print('  -p            Print unused byte value ranges per file size in pages.')
	print('  --            Treat remaining arguments as file names.')

def main():
	args = sys.argv[1:]
	if not args:
		printHelp()
		return
	optionsMode = True
	histogramMode = False
	allBytesMode = 0
	while args:
		arg = args.pop(0)
		if optionsMode and arg == '--':
			optionsMode = False
		elif optionsMode and arg == '-h':
			histogramMode = True
		elif optionsMode and arg == '-n' and args:
			histogramMode = False
			allBytesMode = int(args.pop(0))
		elif optionsMode and arg == '-b':
			histogramMode = False
			allBytesMode = 1
		elif optionsMode and arg == '-p':
			histogramMode = False
			allBytesMode = 0
		elif optionsMode and arg == '--help':
			printHelp()
		else:
			print(arg)
			length, histogram = byteHistogram(arg)
			pageLength = ((length + 255) >> 8)
			print('Bytes:\t%d' % length)
			print('Pages:\t%d' % pageLength)
			if length == 0:
				print('File is empty.')
			elif histogramMode:
				print('Histogram of byte values:')
				print(formatHistogram(histogram))
			else:
				pages = allBytesMode if allBytesMode > 0 else pageLength
				phrase = 'byte value ranges' if pages > 1 else 'byte values'
				ranges = freeRanges(histogram, pages)
				if ranges:
					print('Unused %s:' % phrase)
					print(formatRanges(ranges))
				else:
					print('No unused %s found.' % phrase)

if __name__ == '__main__':
	main()
