"""Supported logical shortcut keys for the native output adapters."""
WINDOWS_KEYS = {
    'CTRL':0xA2, 'WIN':0x5B, 'ALT':0xA4, 'SHIFT':0xA0,
    'ENTER':0x0D, 'BACKSPACE':0x08, 'ESC':0x1B, 'SPACE':0x20, 'TAB':0x09,
    'DELETE':0x2E, 'INSERT':0x2D, 'HOME':0x24, 'END':0x23,
    'PAGEUP':0x21, 'PAGEDOWN':0x22, 'LEFT':0x25, 'UP':0x26, 'RIGHT':0x27, 'DOWN':0x28,
    '=':0xBB, '-':0xBD, ',':0xBC, '.':0xBE, '/':0xBF,
}
WINDOWS_KEYS.update({chr(code):code for code in range(ord('A'),ord('Z')+1)})
WINDOWS_KEYS.update({str(n):ord(str(n)) for n in range(10)})
WINDOWS_KEYS.update({f'F{n}':0x6F+n for n in range(1,25)})
WINDOWS_EXTENDED = frozenset(('WIN','DELETE','INSERT','HOME','END','PAGEUP','PAGEDOWN',
                              'LEFT','RIGHT','UP','DOWN'))

MAC_KEYS = {
    'CTRL':59, 'ALT':58, 'SHIFT':56, 'CMD':55, 'FN':63,
    'ENTER':36, 'BACKSPACE':51, 'ESC':53, 'SPACE':49, 'TAB':48,
    'A':0, 'S':1, 'D':2, 'F':3, 'H':4, 'G':5, 'Z':6, 'X':7, 'C':8, 'V':9,
    'B':11, 'Q':12, 'W':13, 'E':14, 'R':15, 'Y':16, 'T':17,
    'O':31, 'U':32, 'I':34, 'P':35, 'L':37, 'J':38, 'K':40, 'N':45, 'M':46,
    '1':18, '2':19, '3':20, '4':21, '5':23, '6':22, '7':26, '8':28, '9':25, '0':29,
    '=':24, '-':27, ',':43, '.':47, '/':44,
    'DELETE':117, 'HOME':115, 'END':119, 'PAGEUP':116, 'PAGEDOWN':121,
    'LEFT':123, 'RIGHT':124, 'DOWN':125, 'UP':126,
}
MAC_KEYS.update(dict(zip((f'F{n}' for n in range(1,21)),
                        (122,120,99,118,96,97,98,100,101,109,103,111,105,107,113,106,64,79,80,90))))
