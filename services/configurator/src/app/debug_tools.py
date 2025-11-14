from sys import stderr, stdout
import inspect
from pprint import pprint
from . import debug_mode as __dbg_mode

__dbg_fptr = stderr


def debug_msg(*message):
    """
    Outputs the message and the caller function to stderr
    :param message: the message to output
    :return: None
    """
    curframe = inspect.currentframe()
    curframe = inspect.getouterframes(curframe, 2)
    if __dbg_mode:
        print('===> Caller: ', curframe[1][3], '(', curframe[1][2], '), message: ', end='', sep='', file=__dbg_fptr)
        # print('Caller: ', curframe[1][3], '(', curframe[1][2], '), message: ', end='', sep='', file=stdout)
        # print('Caller: ', curframe[1][3], f'({curframe[1][2]})', ', message: ', end='', sep='', file=stderr)
        # print('Caller: ', curframe[1], file=stderr)
        for arg in message:
            print(arg, end=' ', file=__dbg_fptr)
        print(file=__dbg_fptr)
    return


def debug_pp(item):
    
    curframe = inspect.currentframe()
    curframe = inspect.getouterframes(curframe, 2)
    if __dbg_mode:
        print('===> Caller: ', curframe[1][3], '(', curframe[1][2], '), message:', sep='', file=__dbg_fptr)
    pprint(item, stream=__dbg_fptr)
    return