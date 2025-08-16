
import sys
from PyPDF2 import PdfMerger

def merge_pdfs(output_path, input_paths):
    pdf_merger = PdfMerger()
    for path in input_paths:
        pdf_merger.append(path)

    with open(output_path, 'wb') as output_file:
        pdf_merger.write(output_file)
    pdf_merger.close()

if __name__ == '__main__':
    output_filename = sys.argv[1]
    input_files = sys.argv[2:]
    merge_pdfs(output_filename, input_files)
