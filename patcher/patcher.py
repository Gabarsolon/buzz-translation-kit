"""Buzz! Romanian patcher.

    python patcher.py                        opens the window
    python patcher.py game.iso [-o out.iso]  command line

The original image is only read. A patched copy is written next to it.
"""
import argparse, glob, hashlib, io, json, lzma, os, struct, sys

CHUNK = 1 << 22


def patch_dir():
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, 'patches')


def read_patch(path):
    with open(path, 'rb') as f:
        if f.read(4) != b'BZP1':
            raise ValueError('%s is not a patch file' % path)
        head = json.loads(f.read(struct.unpack('<I', f.read(4))[0]))
        return head, f.read()


def digest(path, ranges):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for off, n in ranges:
            f.seek(off)
            h.update(f.read(n))
    return h.hexdigest()


def detect(iso_path):
    """-> (header, compressed ops) of the patch that fits this image."""
    size = os.path.getsize(iso_path)
    for p in sorted(glob.glob(os.path.join(patch_dir(), '*.bzp'))):
        head, body = read_patch(p)
        if head['size'] == size and digest(iso_path, head['sources']) == head['source_sha256']:
            return head, body
    raise ValueError('This image does not match any supported game dump. '
                     'Use an unmodified dump of a game listed in the README.')


def apply(iso_path, out_path=None, log=print):
    head, body = detect(iso_path)
    log('Found: %s (%s)' % (head['game'], head['serial']))
    out_path = out_path or os.path.splitext(iso_path)[0] + ' [RO].iso'
    if os.path.abspath(out_path) == os.path.abspath(iso_path):
        raise ValueError('Output must be a different file than the original.')
    log('Copying to %s ...' % out_path)
    part = out_path + '.part'
    ops = io.BytesIO(lzma.decompress(body))
    with open(iso_path, 'rb') as src, open(part, 'w+b') as dst:
        while True:
            block = src.read(CHUNK)
            if not block:
                break
            dst.write(block)
        log('Applying Romanian translation ...')
        while True:
            op = ops.read(1)
            if not op:
                break
            if op == b'W':
                dst.seek(struct.unpack('<QI', ops.read(12))[0])
            elif op == b'C':
                off, n = struct.unpack('<QI', ops.read(12))
                src.seek(off)
                dst.write(src.read(n))
            elif op == b'D':
                dst.write(ops.read(struct.unpack('<I', ops.read(4))[0]))
            else:
                raise ValueError('corrupt patch')
    log('Verifying ...')
    if digest(part, head['regions']) != head['result_sha256']:
        os.remove(part)
        raise ValueError('Verification failed, nothing was written.')
    os.replace(part, out_path)
    log('Done: %s' % out_path)
    return out_path


def gui(initial=''):
    import threading, tkinter as tk
    from tkinter import filedialog, messagebox
    root = tk.Tk()
    root.title('Buzz! Romanian Patcher')
    root.resizable(False, False)
    path = tk.StringVar(value=initial)
    status = tk.StringVar(value='Choose your own Buzz! ISO dump.')

    def browse():
        p = filedialog.askopenfilename(filetypes=[('PS2 disc image', '*.iso'), ('All files', '*.*')])
        if p:
            path.set(p)

    def say(msg):
        root.after(0, status.set, msg)

    def work(p):
        try:
            out = apply(p, log=say)
            root.after(0, messagebox.showinfo, 'Patched', 'Romanian ISO written to:\n' + out)
        except Exception as e:
            say('Failed.')
            root.after(0, messagebox.showerror, 'Error', str(e))
        finally:
            root.after(0, lambda: button.config(state='normal'))

    def start():
        if not path.get():
            return browse()
        button.config(state='disabled')
        threading.Thread(target=work, args=(path.get(),), daemon=True).start()

    tk.Entry(root, textvariable=path, width=60).grid(row=0, column=0, padx=8, pady=8)
    tk.Button(root, text='Browse...', command=browse).grid(row=0, column=1, padx=(0, 8))
    button = tk.Button(root, text='Patch to Romanian', command=start)
    button.grid(row=1, column=0, columnspan=2, pady=4)
    tk.Label(root, textvariable=status, wraplength=460, justify='left').grid(
        row=2, column=0, columnspan=2, padx=8, pady=(4, 8))
    root.mainloop()


def main():
    if len(sys.argv) == 1:
        return gui()
    if (sys.platform == 'win32' and getattr(sys, 'frozen', False)
            and len(sys.argv) == 2 and not sys.argv[1].startswith('-')):   # ISO dragged onto the exe
        return gui(sys.argv[1])
    ap = argparse.ArgumentParser(description='Patch a Buzz! PS2 ISO to Romanian.')
    ap.add_argument('iso')
    ap.add_argument('-o', '--output')
    a = ap.parse_args()
    try:
        apply(a.iso, a.output)
    except (OSError, ValueError) as e:
        sys.exit('error: %s' % e)


if __name__ == '__main__':
    main()
