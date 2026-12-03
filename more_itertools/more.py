__lazy_modules__ = frozenset({'queue', 'threading'})

import types
from bisect import bisect_left
from collections import Counter, defaultdict, deque
from collections.abc import Sequence
from functools import cached_property, partial, wraps
from heapq import heapify, heapreplace
from itertools import (
    chain,
    compress,
    count,
    cycle,
    dropwhile,
    groupby,
    islice,
    pairwise,
    permutations,
    product,
    repeat,
    starmap,
    takewhile,
    tee,
    zip_longest,
)
from math import ceil, comb, e, exp, floor, fsum, gcd, log, log1p, perm, prod, tau
from operator import getitem, gt, is_not, itemgetter, lt, ne, sub
from queue import Empty, Queue
from random import random, randrange, shuffle, uniform
from sys import maxsize
from threading import Lock
from time import monotonic

from .recipes import (
    _marker,
    all_equal,
    batched,
    consume,
    first_true,
    flatten,
    is_prime,
    nth,
    powerset,
    sieve,
    take,
    unique_everseen,
)

__all__ = (
    'AbortThread SequenceView adjacent all_unique always_iterable '
    'always_reversible argmax argmin bucket callback_iter chunked '
    'chunked_even circular_shifts classify_unique collapse combination_index '
    'combination_with_replacement_index concurrent_tee consecutive_groups '
    'constrained_batches consumer count_cycle countable derangements dft '
    'difference distinct_combinations distinct_permutations distribute '
    'divide doublestarmap duplicates_everseen duplicates_justseen exactly_n '
    'extract filter_except filter_map first gray_product groupby_transform '
    'ichunked idft iequals ilen interleave interleave_evenly '
    'interleave_longest interleave_randomly intersperse is_sorted '
    'islice_extended iter_suppress iterate join_mappings last locate '
    'longest_common_prefix lstrip make_decorator map_except map_if '
    'map_reduce mark_ends minmax nth_combination_with_replacement '
    'nth_or_last nth_permutation nth_prime nth_product numeric_range one '
    'only outer_product padded partial_product partitions peekable '
    'permutation_index powerset_of_sets product_index raise_ '
    'random_ordered_range repeat_each repeat_last replace rlocate rstrip '
    'run_length sample seekable serialize set_partitions side_effect '
    'sized_iterator sliced sort_together split_after split_at split_before '
    'split_into split_when spy stagger strictly_n strip subfactorial '
    'substrings substrings_indexes synchronized takewhile_inclusive '
    'time_limited unique_in_window unique_to_each unzip value_chain windowed '
    'windowed_complete with_iter zip_broadcast zip_offset'
).split()

try:
    from math import sumprod as _fsumprod
except ImportError:

    def _exact_product(x, y):
        # Dekker's product: the two floats returned sum to x * y exactly.
        splitter = 134217729.0  # 2 ** 27 + 1
        t = x * splitter
        x_hi = t - (t - x)
        x_lo = x - x_hi
        t = y * splitter
        y_hi = t - (t - y)
        y_lo = y - y_hi
        p = x * y
        return p, ((x_hi * y_hi - p) + x_hi * y_lo + x_lo * y_hi) + x_lo * y_lo

    def _fsumprod(p, q):
        return fsum(chain.from_iterable(map(_exact_product, p, q)))


def _exact_len(parts, n, message):
    for part in parts:
        if len(part) != n:
            raise ValueError(message)
        yield part


def chunked(iterable, n, strict=False):
    if n is not None and n < 0:
        raise ValueError('n must be at least 0')
    chunks = iter(partial(take, n, iter(iterable)), [])
    if not strict:
        return chunks
    if n is None:
        raise ValueError('n must not be None when using strict mode.')
    return _exact_len(chunks, n, 'iterable is not divisible by n.')


def _or_default(default, name):
    if default is _marker:
        raise ValueError(
            f'{name}() was called on an empty iterable, '
            'and no default value was provided.'
        )
    return default


def first(iterable, default=_marker):
    for item in iterable:
        return item
    return _or_default(default, 'first')


def last(iterable, default=_marker):
    try:
        if getattr(iterable, '__reversed__', None):
            return next(reversed(iterable))
        return deque(iterable, maxlen=1)[-1]
    except (IndexError, StopIteration):
        return _or_default(default, 'last')


def nth_or_last(iterable, n, default=_marker):
    return last(islice(iterable, n + 1), default=default)


class peekable:
    def __init__(self, iterable):
        self._it = iter(iterable)
        self._cache = deque()

    def __iter__(self):
        return self

    def __bool__(self):
        try:
            self.peek()
        except StopIteration:
            return False
        return True

    def peek(self, default=_marker):
        if not self._cache:
            try:
                self._cache.append(next(self._it))
            except StopIteration:
                if default is _marker:
                    raise
                return default
        return self._cache[0]

    def prepend(self, *items):
        self._cache.extendleft(reversed(items))

    __class_getitem__ = classmethod(types.GenericAlias)

    def __next__(self):
        if self._cache:
            return self._cache.popleft()
        return next(self._it)

    def __getitem__(self, index):
        cache = self._cache
        if isinstance(index, slice):
            return self._get_slice(index)
        if index < 0:
            cache.extend(self._it)
        elif index >= len(cache):
            cache.extend(islice(self._it, index + 1 - len(cache)))
        return cache[index]

    def _get_slice(self, index):
        cache = self._cache
        if index.step == 0:
            raise ValueError('slice step cannot be zero')
        backward = (index.step or 1) < 0
        start, stop = index.start, index.stop
        if start is None:
            start = -1 if backward else 0
        if stop is None:
            stop = 0 if backward else maxsize
        # Negative positions count from the end, which needs every item.
        if start < 0 or stop < 0:
            cache.extend(self._it)
        else:
            needed = min(max(start, stop) + 1, maxsize) - len(cache)
            cache.extend(islice(self._it, max(needed, 0)))
        return list(cache)[index]


def consumer(func):
    @wraps(func)
    def primed(*args, **kwargs):
        gen = func(*args, **kwargs)
        next(gen)
        return gen

    return primed


def ilen(iterable):
    return sum(map(len, zip(iterable)))


def iterate(func, start):
    try:
        while True:
            yield start
            start = func(start)
    except StopIteration:
        pass


def with_iter(context_manager):
    with context_manager as iterable:
        yield from iterable


class sized_iterator:
    def __init__(self, iterable, length):
        self._iterator = iter(iterable)
        self._length = length

    def __next__(self):
        return next(self._iterator)

    def __iter__(self):
        return self

    def __len__(self):
        return self._length


def _sole(iterable, too_long):
    """The only item of `iterable`, or `_marker` when it has none."""
    iterator = iter(iterable)
    value = next(iterator, _marker)
    if value is not _marker:
        extra = next(iterator, _marker)
        if extra is not _marker:
            if too_long is not None:
                raise too_long
            raise ValueError(
                f'Expected exactly one item in iterable, but got {value!r}, '
                f'{extra!r}, and perhaps more.'
            )
    return value


def one(iterable, too_short=None, too_long=None):
    value = _sole(iterable, too_long)
    if value is not _marker:
        return value
    if too_short is not None:
        raise too_short
    raise ValueError('too few items in iterable (expected 1)')


def raise_(exception, *args):
    raise exception(*args)


def strictly_n(iterable, n, too_short=None, too_long=None):
    iterator = iter(iterable)
    sent = 0
    for item in islice(iterator, n):
        yield item
        sent += 1
    if sent < n:
        if too_short is None:
            raise ValueError(f'Too few items in iterable (got {sent})')
        too_short(sent)
    elif next(iterator, _marker) is not _marker:
        if too_long is None:
            raise ValueError(
                f'Too many items in iterable (got at least {n + 1})'
            )
        too_long(n + 1)


def _lex_arrangements(items, r):
    """The r-length arrangements of the sorted list `items`, each once, in lexicographic order."""
    size = len(items)
    shortened = r < size
    while True:
        if shortened:
            yield tuple(items[:r])
            # With the unused items descending, this is the last ordering
            # that starts with the prefix; the next one has the next prefix.
            items[r:] = items[: r - size - 1 : -1]
            i = r - 1
        else:
            yield tuple(items)
            i = size - 2
        while i >= 0 and not items[i] < items[i + 1]:
            i -= 1
        if i < 0:
            return
        j = size - 1
        while not items[i] < items[j]:
            j -= 1
        items[i], items[j] = items[j], items[i]
        items[i + 1 :] = items[:i:-1]


def distinct_permutations(iterable, r=None):
    items = list(iterable)
    try:
        items.sort()
        equals = None
    except TypeError:
        # Unorderable items are arranged by the position of the first item
        # equal to them, and each position stands for those items in turn.
        firsts = [items.index(item) for item in items]
        groups = defaultdict(list)
        for first_position, item in zip(firsts, items):
            groups[first_position].append(item)
        equals = {i: cycle(group) for i, group in groups.items()}
        items = sorted(firsts)
    if r is None:
        r = len(items)
    if not 0 < r <= len(items):
        return iter(() if r else ((),))
    arrangements = _lex_arrangements(items, r)
    if equals is None:
        return arrangements
    return (tuple(next(equals[i]) for i in a) for a in arrangements)


def derangements(iterable, r=None):
    pool = tuple(iterable)
    positions = range(len(pool))
    moved = map(map, repeat(ne), permutations(positions, r), repeat(positions))
    return compress(permutations(pool, r), map(all, moved))


def intersperse(e, iterable, n=1):
    if n == 0:
        raise ValueError('n must be > 0')
    chunks = zip(iterable) if n == 1 else chunked(iterable, n)
    return flatten(islice(interleave(repeat((e,)), chunks), 1, None))


def unique_to_each(*iterables):
    pools = [list(it) for it in iterables]
    owners = Counter(chain.from_iterable(map(set, pools)))
    single = {item for item, n in owners.items() if n == 1}
    return [[item for item in pool if item in single] for pool in pools]


def windowed(seq, n, fillvalue=None, step=1):
    if n <= 0:
        raise ValueError('n must be > 0')
    if step < 1:
        raise ValueError('step must be >= 1')
    iterator = iter(seq)
    window = deque(islice(iterator, n), maxlen=n)
    if not window:
        return
    window.extend(repeat(fillvalue, n - len(window)))
    yield tuple(window)
    # The padding completes a last step that the input leaves unfinished.
    rest = chain(iterator, repeat(fillvalue, min(step, n) - 1))
    for _ in zip(*[map(window.append, rest)] * step):
        yield tuple(window)


def substrings(iterable):
    seq = tuple(iterable)
    size = len(seq)
    for length in range(1, size + 1):
        slices = map(slice, range(size - length + 1), range(length, size + 1))
        yield from map(getitem, repeat(seq), slices)


def substrings_indexes(seq, reverse=False):
    lengths = range(1, len(seq) + 1)
    if reverse:
        lengths = lengths[::-1]
    return (
        (seq[i : i + length], i, i + length)
        for length in lengths
        for i in range(len(seq) - length + 1)
    )


class bucket:
    def __init__(self, iterable, key, validator=None):
        self._it = iter(iterable)
        self._key = key
        self._cache = defaultdict(deque)
        self._validator = (lambda x: True) if validator is None else validator

    def __contains__(self, value):
        if not self._validator(value):
            return False
        for item in self[value]:
            self._cache[value].appendleft(item)
            return True
        return False

    def _get_values(self, value):
        while True:
            if self._cache.get(value):
                yield self._cache[value].popleft()
                continue
            for item in self._it:
                item_value = self._key(item)
                if item_value == value:
                    # Makes the key known to __iter__ though nothing is stored.
                    self._cache.setdefault(value, deque())
                    yield item
                    break
                if self._validator(item_value):
                    self._cache[item_value].append(item)
            else:
                return

    def __iter__(self):
        for item in self._it:
            item_value = self._key(item)
            if self._validator(item_value):
                self._cache[item_value].append(item)
        return iter(self._cache)

    def __getitem__(self, value):
        if not self._validator(value):
            return iter(())
        return self._get_values(value)


def spy(iterable, n=1):
    rest, ahead = tee(iterable)
    return take(n, ahead), rest


def interleave(*iterables):
    return chain.from_iterable(zip(*iterables))


def interleave_longest(*iterables):
    rounds = zip_longest(*iterables, fillvalue=_marker)
    return filter(partial(is_not, _marker), flatten(rounds))


def interleave_evenly(iterables, lengths=None):
    if lengths is None:
        try:
            lengths = [len(it) for it in iterables]
        except TypeError:
            raise ValueError(
                'Iterable lengths could not be determined automatically. '
                'Specify them with the lengths keyword.'
            )
    elif len(iterables) != len(lengths):
        raise ValueError('Mismatching number of iterables and lengths.')
    dims = len(lengths)
    if not dims:
        return
    order = sorted(range(dims), key=lambda i: lengths[i], reverse=True)
    (longest, primary), *others = [
        (lengths[i], iter(iterables[i])) for i in order
    ]
    # Bresenham's line algorithm: each shorter iterable emits an item
    # whenever its error term falls below zero.
    errors = [longest // dims] * len(others)
    remaining = sum(lengths)
    while remaining:
        yield next(primary)
        remaining -= 1
        for i, (length, iterator) in enumerate(others):
            errors[i] -= length
            if errors[i] < 0:
                yield next(iterator)
                remaining -= 1
                errors[i] += longest


def interleave_randomly(*iterables):
    live = [iter(it) for it in iterables]
    while live:
        i = randrange(len(live))
        try:
            yield next(live[i])
        except StopIteration:
            live[i] = live[-1]
            live.pop()


def collapse(iterable, base_type=None, levels=None):
    atoms = (str, bytes) if base_type is None else ((str, bytes), base_type)
    stack = [(0, iter((iterable,)))]
    while stack:
        level, nodes = stack[-1]
        if levels is not None and level > levels:
            yield from nodes
            stack.pop()
            continue
        for node in nodes:
            if isinstance(node, atoms):
                yield node
                continue
            try:
                children = iter(node)
            except TypeError:
                yield node
            else:
                stack.append((level + 1, children))
                break
        else:
            stack.pop()


def side_effect(func, iterable, chunk_size=None, before=None, after=None):
    try:
        if before is not None:
            before()
        if chunk_size is None:
            for item in iterable:
                func(item)
                yield item
        else:
            for chunk in chunked(iterable, chunk_size):
                func(chunk)
                yield from chunk
    finally:
        if after is not None:
            after()


def sliced(seq, n, strict=False):
    if n < 0:
        raise ValueError('n must be at least 0')
    slices = takewhile(len, (seq[i : i + n] for i in count(0, n)))
    if strict:
        return _exact_len(slices, n, 'seq is not divisible by n.')
    return slices


def split_at(iterable, pred, maxsplit=-1, keep_separator=False):
    iterator = iter(iterable)
    buf = []
    if maxsplit:
        for item in iterator:
            if not pred(item):
                buf.append(item)
                continue
            yield buf
            if keep_separator:
                yield [item]
            buf = []
            maxsplit -= 1
            if not maxsplit:
                break
    buf.extend(iterator)
    yield buf


def split_before(iterable, pred, maxsplit=-1):
    iterator = iter(iterable)
    buf = []
    if maxsplit:
        for item in iterator:
            if pred(item) and buf:
                yield buf
                buf = []
                maxsplit -= 1
            buf.append(item)
            if not maxsplit:
                break
    buf.extend(iterator)
    if buf:
        yield buf


def split_after(iterable, pred, maxsplit=-1):
    iterator = iter(iterable)
    buf = []
    if maxsplit:
        for item in iterator:
            buf.append(item)
            if pred(item):
                yield buf
                buf = []
                maxsplit -= 1
                if not maxsplit:
                    break
    buf.extend(iterator)
    if buf:
        yield buf


def split_when(iterable, pred, maxsplit=-1):
    iterator = iter(iterable)
    buf = take(1, iterator)
    if maxsplit:
        for item in iterator:
            if pred(buf[-1], item):
                yield buf
                buf = []
                maxsplit -= 1
            buf.append(item)
            if not maxsplit:
                break
    buf.extend(iterator)
    if buf:
        yield buf


def split_into(iterable, sizes):
    iterator = iter(iterable)
    for size in sizes:
        if size is None:
            yield list(iterator)
            return
        yield take(size, iterator)


def padded(iterable, fillvalue=None, n=None, next_multiple=False):
    iterator = iter(iterable)
    filled = chain(iterator, repeat(fillvalue))
    if n is None:
        return filled
    if n < 1:
        raise ValueError('n must be at least 1')
    if next_multiple:
        return chain.from_iterable(
            chain((head,), islice(filled, n - 1)) for head in iterator
        )
    return chain(islice(filled, n), iterator)


def repeat_each(iterable, n=2):
    return chain.from_iterable(map(repeat, iterable, repeat(n)))


def repeat_last(iterable, default=None):
    item = _marker
    for item in iterable:
        yield item
    yield from repeat(default if item is _marker else item)


def distribute(n, iterable):
    if n < 1:
        raise ValueError('n must be at least 1')
    return [
        islice(child, i, None, n) for i, child in enumerate(tee(iterable, n))
    ]


def stagger(iterable, offsets=(-1, 0, 1), longest=False, fillvalue=None):
    return zip_offset(
        *tee(iterable, len(offsets)),
        offsets=offsets,
        longest=longest,
        fillvalue=fillvalue,
    )


def zip_offset(*iterables, offsets, longest=False, fillvalue=None):
    if len(iterables) != len(offsets):
        raise ValueError("Number of iterables and offsets didn't match")
    shifted = [
        chain(repeat(fillvalue, -offset), it)
        if offset < 0
        else islice(it, offset, None)
        if offset > 0
        else it
        for it, offset in zip(iterables, offsets)
    ]
    if longest:
        return zip_longest(*shifted, fillvalue=fillvalue)
    return zip(*shifted)


def sort_together(
    iterables, key_list=(0,), key=None, reverse=False, strict=False
):
    key_list = tuple(key_list)
    sort_key = pick = itemgetter(*key_list)
    if key is not None:
        if len(key_list) == 1:
            sort_key = lambda row: key(pick(row))
        else:
            sort_key = lambda row: key(*pick(row))
    rows = sorted(zip(*iterables, strict=strict), key=sort_key, reverse=reverse)
    return list(zip(*rows, strict=strict))


def unzip(iterable):
    head, iterable = spy(iterable)
    if not head:
        return ()
    return tuple(
        iter_suppress(map(itemgetter(i), copy), IndexError)
        for i, copy in enumerate(tee(iterable, len(head[0])))
    )


def divide(n, iterable):
    if n < 1:
        raise ValueError('n must be at least 1')
    try:
        iterable[:0]
    except TypeError:
        seq = tuple(iterable)
    else:
        seq = iterable
    size, extra = divmod(len(seq), n)
    bounds = [size * i + min(i, extra) for i in range(n + 1)]
    return [iter(seq[a:b]) for a, b in pairwise(bounds)]


def always_iterable(obj, base_type=(str, bytes)):
    if obj is None:
        return iter(())
    if base_type is None or not isinstance(obj, base_type):
        try:
            return iter(obj)
        except TypeError:
            pass
    return iter((obj,))


def adjacent(predicate, iterable, distance=1):
    if distance < 0:
        raise ValueError('distance must be at least 0')
    tested, items = tee(iterable)
    padding = [False] * distance
    hits = chain(padding, map(predicate, tested), padding)
    return zip(map(any, windowed(hits, 2 * distance + 1)), items)


def groupby_transform(iterable, keyfunc=None, valuefunc=None, reducefunc=None):
    groups = groupby(iterable, keyfunc)
    if valuefunc:
        groups = ((k, map(valuefunc, g)) for k, g in groups)
    if reducefunc:
        groups = ((k, reducefunc(g)) for k, g in groups)
    return groups


class numeric_range(Sequence):
    _EMPTY_HASH = hash(range(0, 0))

    def __init__(self, *args):
        argc = len(args)
        if argc == 0:
            raise TypeError(
                f'numeric_range expected at least 1 argument, got {argc}'
            )
        if argc > 3:
            raise TypeError(
                f'numeric_range expected at most 3 arguments, got {argc}'
            )
        if argc == 1:
            args = (type(args[0])(0), args[0])
        if argc < 3:
            args = (*args, type(args[1] - args[0])(1))
        self._start, self._stop, self._step = args
        self._zero = type(self._step)(0)
        if self._step == self._zero:
            raise ValueError('numeric_range() arg 3 must not be zero')
        self._growing = self._step > self._zero

    def __bool__(self):
        if self._growing:
            return self._start < self._stop
        return self._start > self._stop

    def __contains__(self, elem):
        try:
            self.index(elem)
        except ValueError:
            return False
        return True

    def _identity(self):
        size = self._len
        return (
            size,
            self._start if size else None,
            self._step if size > 1 else None,
        )

    def __eq__(self, other):
        if not isinstance(other, numeric_range):
            return False
        return self is other or self._identity() == other._identity()

    def __getitem__(self, key):
        if isinstance(key, int):
            return self._get_by_index(key)
        if isinstance(key, slice):
            start, stop, step = key.indices(self._len)
            return numeric_range(
                self._at(start), self._at(stop), self._step * step
            )
        raise TypeError(
            'numeric range indices must be '
            f'integers or slices, not {type(key).__name__}'
        )

    def __hash__(self):
        return hash(self._identity())

    def __iter__(self):
        start, step = self._start, self._step
        inside = partial(gt if self._growing else lt, self._stop)
        return takewhile(inside, (start + i * step for i in count()))

    def __len__(self):
        return self._len

    @cached_property
    def _len(self):
        if self._growing:
            distance, step = self._stop - self._start, self._step
        else:
            distance, step = self._start - self._stop, -self._step
        if distance <= self._zero:
            return 0
        q, r = divmod(distance, step)
        n = int(q) + int(r != self._zero)
        # The division can be off by one with inexact numbers.
        while n and not self._before_stop(n - 1):
            n -= 1
        while self._before_stop(n):
            n += 1
        return n

    def _at(self, i):
        return self._start + i * self._step

    def _get_by_index(self, i):
        if i < 0:
            i += self._len
        if not 0 <= i < self._len:
            raise IndexError('numeric range object index out of range')
        return self._at(i)

    def _before_stop(self, i):
        value = self._at(i)
        return value < self._stop if self._growing else value > self._stop

    def __reduce__(self):
        return numeric_range, (self._start, self._stop, self._step)

    def __repr__(self):
        step = '' if self._step == 1 else f', {self._step!r}'
        return f'numeric_range({self._start!r}, {self._stop!r}{step})'

    def __reversed__(self):
        start, step = self._start, self._step
        return (start + i * step for i in reversed(range(self._len)))

    def count(self, value):
        return int(value in self)

    def index(self, value):
        if self._growing:
            inside = self._start <= value < self._stop
            offset, step = value - self._start, self._step
        else:
            inside = self._start >= value > self._stop
            offset, step = self._start - value, -self._step
        if inside:
            return self._index_near(int(divmod(offset, step)[0]), value)
        raise ValueError(f'{value} is not in numeric range')

    def _index_near(self, i, value):
        # The division can land one below the index with inexact numbers.
        for i in (i, i + 1):
            if 0 <= i < self._len and self._at(i) == value:
                return i
        raise ValueError(f'{value} is not in numeric range')


def count_cycle(iterable, n=None):
    seq = tuple(iterable)
    if n is not None:
        return product(range(n), seq)
    if not seq:
        return iter(())
    return zip(repeat_each(count(), len(seq)), cycle(seq))


def mark_ends(iterable):
    iterator = iter(iterable)
    held = next(iterator, _marker)
    if held is _marker:
        return
    is_first = True
    for item in iterator:
        yield is_first, False, held
        held = item
        is_first = False
    yield is_first, True, held


def locate(iterable, pred=bool, window_size=None):
    if window_size is None:
        return compress(count(), map(pred, iterable))
    if window_size < 1:
        raise ValueError('window size must be at least 1')
    windows = windowed(iterable, window_size, fillvalue=_marker)
    return compress(
        count(),
        (pred(*(x for x in window if x is not _marker)) for window in windows),
    )


def longest_common_prefix(iterables):
    return (column[0] for column in takewhile(all_equal, zip(*iterables)))


def lstrip(iterable, pred):
    return dropwhile(pred, iterable)


def rstrip(iterable, pred):
    held = []
    for item in iterable:
        if pred(item):
            held.append(item)
        else:
            yield from held
            held.clear()
            yield item


def strip(iterable, pred):
    return rstrip(lstrip(iterable, pred), pred)


class islice_extended:
    def __init__(self, iterable, *args):
        iterator = iter(iterable)
        self._iterator = (
            _islice_helper(iterator, slice(*args)) if args else iterator
        )

    def __iter__(self):
        return self

    def __next__(self):
        return next(self._iterator)

    def __getitem__(self, key):
        if isinstance(key, slice):
            return islice_extended(_islice_helper(self._iterator, key))
        raise TypeError('islice_extended.__getitem__ argument must be a slice')


def _islice_helper(it, s):
    """Slices an iterator as a list would be, reading no more than needed."""
    start, stop, step = s.start, s.stop, s.step
    if step == 0:
        raise ValueError('step argument must be a non-zero integer or None.')
    step = step or 1
    if step > 0:
        start = start or 0
        if start < 0:
            cache = deque(maxlen=-start)
            size = ilen(map(cache.append, it))
            if stop is None:
                stop = size
            elif stop < 0:
                stop += size
            # Popping lets go of each cached item as soon as it is passed.
            for i in range(min(stop, size) - (size - len(cache))):
                if i % step:
                    cache.popleft()
                else:
                    yield cache.popleft()
        elif stop is not None and stop < 0:
            consume(it, start)
            cache = deque(islice(it, -stop))
            for i, item in enumerate(it):
                if i % step:
                    cache.popleft()
                else:
                    yield cache.popleft()
                cache.append(item)
        else:
            yield from islice(it, start, stop, step)
    elif stop is not None and stop < 0:
        cache = deque(maxlen=-stop - 1)
        size = ilen(map(cache.append, it))
        if start is None or start < 0:
            yield from list(cache)[start:stop:step]
        else:
            yield from list(cache)[min(start - size, -1) :: step]
    else:
        if stop is not None:
            consume(it, stop + 1)
        if start is None or start < 0:
            n = None
        else:
            n = start + 1 if stop is None else max(start - stop, 0)
            start = None
        cache = take(n, it)
        yield from cache[start::step]


def always_reversible(iterable):
    try:
        return reversed(iterable)
    except TypeError:
        return reversed(list(iterable))


def consecutive_groups(iterable, ordering=None):
    if ordering is None:
        offset = lambda pair: pair[0] - pair[1]
    else:
        offset = lambda pair: pair[0] - ordering(pair[1])
    for _, group in groupby(enumerate(iterable), offset):
        yield map(itemgetter(1), group)


def difference(iterable, func=sub, *, initial=None):
    earlier, later = tee(iterable)
    head = take(1, later)
    if not head:
        return iter([])
    steps = map(func, later, earlier)
    return steps if initial is not None else chain(head, steps)


class SequenceView(Sequence):
    def __init__(self, target):
        if not isinstance(target, Sequence):
            raise TypeError
        self._target = target

    def __getitem__(self, index):
        return self._target[index]

    def __len__(self):
        return len(self._target)

    def __repr__(self):
        return f'{self.__class__.__name__}({self._target!r})'


class seekable:
    def __init__(self, iterable, maxlen=None):
        # Without a cache there is nothing to step back in, so peeking
        # is left to a peekable source.
        self._maxlen_zero = maxlen == 0
        self._source = peekable(iterable) if self._maxlen_zero else iter(iterable)
        self._cache = [] if maxlen is None else deque([], maxlen)
        # Position in the cache of the next item, None when past its end.
        self._index = None

    def __iter__(self):
        return self

    def __next__(self):
        if self._index is not None:
            try:
                item = self._cache[self._index]
            except IndexError:
                self._index = None
            else:
                self._index += 1
                return item
        item = next(self._source)
        self._cache.append(item)
        return item

    def __bool__(self):
        try:
            self.peek()
        except StopIteration:
            return False
        return True

    def peek(self, default=_marker):
        if self._maxlen_zero:
            return self._source.peek(default)
        try:
            peeked = next(self)
        except StopIteration:
            if default is _marker:
                raise
            return default
        if self._index is None:
            self._index = len(self._cache)
        self._index -= 1
        return peeked

    def elements(self):
        return SequenceView(self._cache)

    def seek(self, index):
        self._index = index
        ahead = index - len(self._cache)
        if ahead > 0:
            consume(self, ahead)

    def relative_seek(self, count):
        if self._index is None:
            self._index = len(self._cache)
        self.seek(max(self._index + count, 0))

    def __getitem__(self, index):
        return self._cache[index]


class run_length:
    @staticmethod
    def encode(iterable):
        return ((key, ilen(group)) for key, group in groupby(iterable))

    @staticmethod
    def decode(iterable):
        return chain.from_iterable(starmap(repeat, iterable))


def exactly_n(iterable, n, predicate=bool):
    return n >= 0 and ilen(islice(filter(predicate, iterable), n + 1)) == n


def circular_shifts(iterable, steps=1):
    items = deque(iterable)
    if steps == 0:
        raise ValueError('Steps should be a non-zero integer')
    for _ in range(len(items) // gcd(len(items), steps)):
        yield tuple(items)
        items.rotate(-steps)


def make_decorator(wrapping_func, result_index=0):
    def decorator(*wrapping_args, **wrapping_kwargs):
        def decorate(f):
            def wrapped(*args, **kwargs):
                call_args = list(wrapping_args)
                call_args.insert(result_index, f(*args, **kwargs))
                return wrapping_func(*call_args, **wrapping_kwargs)

            return wrapped

        return decorate

    return decorator


def map_reduce(iterable, keyfunc, valuefunc=None, reducefunc=None):
    groups = defaultdict(list)
    for item in iterable:
        groups[keyfunc(item)].append(
            item if valuefunc is None else valuefunc(item)
        )
    if reducefunc is not None:
        for key, values in groups.items():
            groups[key] = reducefunc(values)
    groups.default_factory = None
    return groups


def rlocate(iterable, pred=bool, window_size=None):
    if window_size is None:
        try:
            size = len(iterable)
            return (size - i - 1 for i in locate(reversed(iterable), pred))
        except TypeError:
            pass
    return reversed(list(locate(iterable, pred, window_size)))


def replace(iterable, pred, substitutes, count=None, window_size=1):
    if window_size < 1:
        raise ValueError('window_size must be at least 1')
    substitutes = tuple(substitutes)
    windows = windowed(
        chain(iterable, repeat(_marker, window_size - 1)), window_size
    )
    replaced = 0
    for window in windows:
        args = tuple(x for x in window if x is not _marker)
        if not args:
            continue
        if pred(*args) and (count is None or replaced < count):
            replaced += 1
            yield from substitutes
            consume(windows, window_size - 1)
        else:
            yield args[0]


def partitions(iterable):
    seq = list(iterable)
    for cuts in powerset(range(1, len(seq))):
        yield [seq[a:b] for a, b in pairwise((0, *cuts, len(seq)))]


def set_partitions(iterable, k=None, min_size=None, max_size=None):
    items = list(iterable)
    n = len(items)
    if k is not None:
        if k < 1:
            raise ValueError(
                "Can't partition in a negative or zero number of groups"
            )
        if k > n:
            return
    smallest = 0 if min_size is None else min_size
    largest = n if max_size is None else max_size
    if smallest > largest:
        return

    def split(pool, parts):
        if parts == 1:
            yield [pool]
        elif parts == len(pool):
            yield [[item] for item in pool]
        else:
            head, *rest = pool
            for blocks in split(rest, parts - 1):
                yield [[head], *blocks]
            for blocks in split(rest, parts):
                for i, block in enumerate(blocks):
                    yield [*blocks[:i], [head, *block], *blocks[i + 1 :]]

    for parts in range(1, n + 1) if k is None else (k,):
        for blocks in split(items, parts):
            if all(smallest <= len(block) <= largest for block in blocks):
                yield blocks


class time_limited:
    def __init__(self, limit_seconds, iterable):
        if limit_seconds < 0:
            raise ValueError('limit_seconds must be positive')
        self.limit_seconds = limit_seconds
        self._iterator = iter(iterable)
        self._start_time = monotonic()
        self.timed_out = False

    def __iter__(self):
        return self

    def __next__(self):
        if self.limit_seconds:
            item = next(self._iterator)
            if monotonic() - self._start_time <= self.limit_seconds:
                return item
        self.timed_out = True
        raise StopIteration


def only(iterable, default=None, too_long=None):
    value = _sole(iterable, too_long)
    return default if value is _marker else value


def ichunked(iterable, n):
    if n is not None and n < 0:
        raise ValueError('n must be at least 0')
    if n == 0:
        return
    iterator = iter(iterable)
    for head in iterator:
        rest = islice(iterator, n - 1)
        # What the chunk has not read when the next one is asked for.
        unread = []
        yield chain([head], rest, unread)
        unread.extend(rest)


def iequals(*iterables):
    try:
        return all(map(all_equal, zip(*iterables, strict=True)))
    except ValueError:
        return False


def distinct_combinations(iterable, r):
    if r < 0:
        raise ValueError('r must be non-negative')
    if r == 0:
        yield ()
        return
    pool = tuple(iterable)
    by_value = itemgetter(1)
    combo = []
    # One iterator per chosen position, over the distinct later candidates.
    levels = [unique_everseen(enumerate(pool), key=by_value)]
    while levels:
        del combo[len(levels) - 1 :]
        for i, item in levels[-1]:
            combo.append(item)
            if len(combo) == r:
                yield tuple(combo)
                combo.pop()
            else:
                levels.append(
                    unique_everseen(
                        islice(enumerate(pool), i + 1, None), key=by_value
                    )
                )
                break
        else:
            levels.pop()


def filter_except(validator, iterable, *exceptions):
    for item in iterable:
        try:
            validator(item)
        except exceptions:
            continue
        yield item


def map_except(function, iterable, *exceptions):
    for item in iterable:
        try:
            yield function(item)
        except exceptions:
            pass


def map_if(iterable, pred, func, func_else=None):
    for item in iterable:
        if pred(item):
            yield func(item)
        else:
            yield item if func_else is None else func_else(item)


def _reservoir(feed, k, strict):
    """Uniform sample of k items; feed(skip) passes over skip items and returns the next."""
    reservoir = []
    try:
        for _ in range(k):
            reservoir.append(feed(0))
    except StopIteration:
        pass
    if strict and len(reservoir) < k:
        raise ValueError('Sample larger than population')
    try:
        w = 1.0
        while True:
            w *= random() ** (1 / k)
            skip = floor(log(random()) / log1p(-w))
            reservoir[randrange(k)] = feed(skip)
    except StopIteration:
        pass
    shuffle(reservoir)
    return reservoir


def _sample_weighted(iterator, k, weights, strict):
    keys = (log(random()) / weight for weight in weights)
    heap = take(k, zip(keys, iterator))
    if strict and len(heap) < k:
        raise ValueError('Sample larger than population')
    heapify(heap)
    # Total weight to pass over before the smallest key is replaced.
    skip = log(random()) / heap[0][0]
    for weight, item in zip(weights, iterator):
        if weight >= skip:
            bound = exp(weight * heap[0][0])
            heapreplace(heap, (log(uniform(bound, 1)) / weight, item))
            skip = log(random()) / heap[0][0]
        else:
            skip -= weight
    result = [item for _, item in heap]
    shuffle(result)
    return result


def _sample_unweighted(iterator, k, strict):
    return _reservoir(lambda skip: next(islice(iterator, skip, None)), k, strict)


def _sample_counted(population, k, counts, strict):
    item = None
    left = 0

    def feed(skip):
        nonlocal item, left
        while left <= skip:
            skip -= left
            item, left = next(population), next(counts)
        left -= skip + 1
        return item

    return _reservoir(feed, k, strict)


def sample(iterable, k, weights=None, *, counts=None, strict=False):
    iterator = iter(iterable)
    if k < 0:
        raise ValueError('k must be non-negative')
    if k == 0:
        return []
    if weights is not None:
        if counts is not None:
            raise TypeError('weights and counts are mutually exclusive')
        return _sample_weighted(iterator, k, iter(weights), strict)
    if counts is not None:
        return _sample_counted(iterator, k, iter(counts), strict)
    return _sample_unweighted(iterator, k, strict)


def is_sorted(iterable, key=None, reverse=False, strict=False):
    pairs = pairwise(iterable if key is None else map(key, iterable))
    if reverse:
        pairs = ((b, a) for a, b in pairs)
    if strict:
        return all(a < b for a, b in pairs)
    return not any(b < a for a, b in pairs)


class AbortThread(BaseException):
    pass


class callback_iter:
    def __init__(self, func, callback_kwd='callback', wait_seconds=0.1):
        self._func = func
        self._callback_kwd = callback_kwd
        self._aborted = False
        self._future = None
        self._wait_seconds = wait_seconds
        # Imported here to keep it out of the import of this module.
        import concurrent.futures

        self._module = concurrent.futures
        self._executor = self._module.ThreadPoolExecutor(max_workers=1)
        self._iterator = self._reader()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self._aborted = True
        self._executor.shutdown()

    def __iter__(self):
        return self

    def __next__(self):
        return next(self._iterator)

    @property
    def done(self):
        return self._future is not None and self._future.done()

    @property
    def result(self):
        if self.done:
            return self._future.result()
        raise RuntimeError('Function has not yet completed')

    def _reader(self):
        calls = Queue()

        def callback(*args, **kwargs):
            if self._aborted:
                raise AbortThread('canceled by user')
            calls.put((args, kwargs))

        future = self._future = self._executor.submit(
            self._func, **{self._callback_kwd: callback}
        )
        while not future.done():
            try:
                item = calls.get(timeout=self._wait_seconds)
            except Empty:
                continue
            yield item
        while not calls.empty():
            yield calls.get_nowait()


def windowed_complete(iterable, n):
    if n < 0:
        raise ValueError('n must be >= 0')
    seq = tuple(iterable)
    if n > len(seq):
        raise ValueError('n must be <= len(seq)')
    for i in range(len(seq) - n + 1):
        yield seq[:i], seq[i : i + n], seq[i + n :]


def all_unique(iterable, key=None):
    hashable = set()
    unhashable = []
    for value in map(key, iterable) if key else iterable:
        try:
            if value in hashable:
                return False
            hashable.add(value)
        except TypeError:
            if value in unhashable:
                return False
            unhashable.append(value)
    return True


def nth_product(index, *iterables, repeat=1):
    pools = [tuple(it) for it in iterables] * repeat
    total = prod(map(len, pools))
    if index < 0:
        index += total
    if not 0 <= index < total:
        raise IndexError
    picked = []
    for pool in reversed(pools):
        index, i = divmod(index, len(pool))
        picked.append(pool[i])
    return tuple(reversed(picked))


def nth_permutation(iterable, r, index):
    pool = list(iterable)
    n = len(pool)
    if r is None:
        r = n
    total = perm(n, r)
    if index < 0:
        index += total
    if not 0 <= index < total:
        raise IndexError
    # Digits of index in the factorial number system, the last pick first.
    picks = []
    for radix in range(n - r + 1, n + 1):
        index, i = divmod(index, radix)
        picks.append(i)
    return tuple(pool.pop(i) for i in reversed(picks))


def nth_combination_with_replacement(iterable, r, index):
    pool = tuple(iterable)
    n = len(pool)
    if r < 0:
        raise ValueError
    total = comb(n + r - 1, r) if n else 0 if r else 1
    if index < 0:
        index += total
    if not 0 <= index < total:
        raise IndexError
    picked = []
    i = 0
    for left in range(r - 1, -1, -1):
        # `ways` combinations start with pool[i] and need `left` more items.
        while (ways := comb(n - i + left - 1, left)) <= index:
            index -= ways
            i += 1
        picked.append(pool[i])
    return tuple(picked)


def value_chain(*args):
    for value in args:
        if isinstance(value, (str, bytes)):
            yield value
            continue
        try:
            items = iter(value)
        except TypeError:
            yield value
        else:
            yield from items


def product_index(element, *iterables, repeat=1):
    element = tuple(element)
    pools = [tuple(it) for it in iterables] * repeat
    if len(element) != len(pools):
        raise ValueError('element is not a product of args')
    index = 0
    for item, pool in zip(element, pools):
        index = index * len(pool) + pool.index(item)
    return index


def combination_index(element, iterable):
    pool = enumerate(iterable)
    positions = []
    for wanted in element:
        for i, item in pool:
            if item == wanted:
                positions.append(i)
                break
        else:
            raise ValueError('element is not a combination of iterable')
    if not positions:
        return 0
    n = last(pool, (i, None))[0] + 1
    k = len(positions)
    # Rank from the end: combinations that come after `element`.
    after = sum(comb(n - 1 - p, k - j) for j, p in enumerate(positions))
    return comb(n, k) - 1 - after


def combination_with_replacement_index(element, iterable):
    element = tuple(element)
    pool = tuple(iterable)
    positions = []
    try:
        i = 0
        for item in element:
            i = pool.index(item, i)
            positions.append(i)
    except ValueError:
        raise ValueError(
            'element is not a combination with replacement of iterable'
        )
    n = len(pool)
    r = len(element)
    return sum(
        comb(r - bisect_left(positions, k) + n - k - 1, n - k)
        for k in range(1, n)
    )


def permutation_index(element, iterable):
    pool = list(iterable)
    index = 0
    for item in element:
        i = pool.index(item)
        index = index * len(pool) + i
        del pool[i]
    return index


class countable:
    def __init__(self, iterable):
        self._iterator = iter(iterable)
        self.items_seen = 0

    def __iter__(self):
        return self

    def __next__(self):
        item = next(self._iterator)
        self.items_seen += 1
        return item


def chunked_even(iterable, n):
    if n < 0:
        raise ValueError('n must be at least 0')
    if n == 0:
        return
    iterator = iter(iterable)
    # With this many items in reserve, a full chunk can be emitted and the
    # rest still divides evenly.
    buffer = take((n - 1) * (n - 2), iterator)
    for _ in islice(map(buffer.append, iterator), n, None, n):
        yield buffer[:n]
        del buffer[:n]
    if not buffer:
        return
    parts = ceil(len(buffer) / n)
    size, larger = divmod(len(buffer), parts)
    start = 0
    for i in range(parts):
        stop = start + size + (i < larger)
        yield buffer[start:stop]
        start = stop


def zip_broadcast(*objects, scalar_types=(str, bytes), strict=False):
    row = list(objects)
    slots = []
    iterators = []
    for i, obj in enumerate(objects):
        if scalar_types and isinstance(obj, scalar_types):
            continue
        try:
            iterators.append(iter(obj))
        except TypeError:
            continue
        slots.append(i)
    if not iterators:
        if row:
            yield tuple(row)
        return
    for values in zip(*iterators, strict=strict):
        for i, value in zip(slots, values):
            row[i] = value
        yield tuple(row)


def unique_in_window(iterable, n, key=None):
    if n <= 0:
        raise ValueError('n must be greater than 0')
    window = deque(maxlen=n)
    counts = Counter()
    for item in iterable:
        if len(window) == n:
            leaving = window[0]
            counts[leaving] -= 1
            if not counts[leaving]:
                del counts[leaving]
        k = item if key is None else key(item)
        if k not in counts:
            yield item
        counts[k] += 1
        window.append(k)


def duplicates_everseen(iterable, key=None):
    hashable = set()
    unhashable = []
    for item in iterable:
        k = item if key is None else key(item)
        try:
            if k in hashable:
                yield item
            else:
                hashable.add(k)
        except TypeError:
            if k in unhashable:
                yield item
            else:
                unhashable.append(k)


def duplicates_justseen(iterable, key=None):
    return chain.from_iterable(
        islice(group, 1, None) for _, group in groupby(iterable, key)
    )


def classify_unique(iterable, key=None):
    hashable = set()
    unhashable = []
    previous = None
    for i, item in enumerate(iterable):
        k = item if key is None else key(item)
        changed = not i or previous != k
        previous = k
        try:
            new = k not in hashable
            if new:
                hashable.add(k)
        except TypeError:
            new = k not in unhashable
            if new:
                unhashable.append(k)
        yield item, changed, new


def minmax(iterable_or_value, *others, key=None, default=_marker):
    iterator = iter((iterable_or_value, *others) if others else iterable_or_value)
    try:
        lo = hi = next(iterator)
    except StopIteration as exc:
        if default is _marker:
            raise ValueError(
                '`minmax()` argument is an empty iterable. '
                'Provide a `default` value to suppress this error.'
            ) from exc
        return default
    # Taking the items in pairs costs three comparisons for two items.
    pairs = zip_longest(iterator, iterator, fillvalue=lo)
    if key is None:
        for x, y in pairs:
            if y < x:
                x, y = y, x
            if x < lo:
                lo = x
            if hi < y:
                hi = y
        return lo, hi
    lo_key = hi_key = key(lo)
    for x, y in pairs:
        x_key, y_key = key(x), key(y)
        if y_key < x_key:
            x, y, x_key, y_key = y, x, y_key, x_key
        if x_key < lo_key:
            lo, lo_key = x, x_key
        if hi_key < y_key:
            hi, hi_key = y, y_key
    return lo, hi


def constrained_batches(
    iterable, max_size, max_count=None, get_len=len, strict=True
):
    if max_size <= 0:
        raise ValueError('maximum size must be greater than zero')
    if max_count is not None and max_count <= 0:
        raise ValueError('maximum count must be greater than zero')
    batch = []
    batch_size = 0
    for item in iterable:
        item_size = get_len(item)
        if strict and item_size > max_size:
            raise ValueError('item size exceeds maximum size')
        if batch and (
            batch_size + item_size > max_size or len(batch) == max_count
        ):
            yield tuple(batch)
            batch = []
            batch_size = 0
        batch.append(item)
        batch_size += item_size
    if batch:
        yield tuple(batch)


def gray_product(*iterables, repeat=1):
    pools = [tuple(it) for it in iterables] * repeat
    if any(len(pool) < 2 for pool in pools):
        raise ValueError('each iterable must have two or more items')
    digits = [0] * len(pools)
    directions = [1] * len(pools)
    while True:
        yield tuple(map(getitem, pools, digits))
        # Reflected Gray code: move the first digit that can still go its
        # way, and turn around those before it.
        for i, pool in enumerate(pools):
            moved = digits[i] + directions[i]
            if 0 <= moved < len(pool):
                digits[i] = moved
                break
            directions[i] = -directions[i]
        else:
            return


def partial_product(*iterables, repeat=1):
    pools = [tuple(it) for it in iterables] * repeat
    if not all(pools):
        return
    current = [pool[0] for pool in pools]
    yield tuple(current)
    for i, pool in enumerate(pools):
        for current[i] in pool[1:]:
            yield tuple(current)


def takewhile_inclusive(predicate, iterable):
    for item in iterable:
        yield item
        if not predicate(item):
            break


def outer_product(func, xs, ys, *args, **kwargs):
    ys = tuple(ys)
    return batched(
        (func(x, y, *args, **kwargs) for x, y in product(xs, ys)), n=len(ys)
    )


def iter_suppress(iterable, *exceptions):
    try:
        yield from iterable
    except exceptions:
        pass


def filter_map(func, iterable):
    for item in iterable:
        mapped = func(item)
        if mapped is not None:
            yield mapped


def powerset_of_sets(iterable, *, baseset=set):
    singletons = dict.fromkeys(map(frozenset, zip(iterable)))
    return starmap(baseset().union, powerset(singletons))


def join_mappings(**field_to_map):
    joined = {}
    for field, mapping in field_to_map.items():
        for key, value in mapping.items():
            joined.setdefault(key, {})[field] = value
    return joined


def _complex_sumprod(v1, v2):
    re1 = [z.real for z in v1]
    im1 = [z.imag for z in v1]
    re2 = [z.real for z in v2]
    im2 = [z.imag for z in v2]
    return complex(
        _fsumprod(re1 + [-x for x in im1], re2 + im2),
        _fsumprod(re1 + im1, im2 + re2),
    )


def _fourier(values, turn):
    size = len(values)
    roots = [e ** (i / size * tau * turn) for i in range(size)]
    for k in range(size):
        yield _complex_sumprod(values, [roots[k * i % size] for i in range(size)])


def dft(xarr):
    return _fourier(xarr, -1j)


def idft(Xarr):
    return (value / len(Xarr) for value in _fourier(Xarr, 1j))


def doublestarmap(func, iterable):
    for item in iterable:
        yield func(**item)


def _nth_prime_bounds(n):
    """Bounds on the n-th prime, counted from one."""
    if n < 1:
        raise ValueError
    if n < 6:
        return n, 2.25 * n
    upper = n * log(n * log(n))
    lower = upper - n
    if n >= 688_383:
        upper -= n * (1.0 - (log(log(n)) - 2.0) / log(n))
    return lower, upper


def nth_prime(n, *, approximate=False):
    lower, upper = _nth_prime_bounds(n + 1)
    if not approximate or n <= 1_000_000:
        return nth(sieve(ceil(upper)), n)
    return first_true(count(floor((lower + upper) / 2) | 1, 2), pred=is_prime)


def argmin(iterable, *, key=None):
    if key is not None:
        iterable = map(key, iterable)
    return min(enumerate(iterable), key=itemgetter(1))[0]


def argmax(iterable, *, key=None):
    if key is not None:
        iterable = map(key, iterable)
    return max(enumerate(iterable), key=itemgetter(1))[0]


def _extract_monotonic(iterator, indices):
    position = -1
    for index in indices:
        if index < 0 or index < position:
            raise ValueError(f'Invalid index: {index}')
        if index > position:
            try:
                value = next(islice(iterator, index - position - 1, None))
            except StopIteration:
                raise IndexError(index) from None
            position = index
        yield value


def _extract_buffered(iterator, ranked):
    """ranked: (index, place in the output) pairs, sorted."""
    values = _extract_monotonic(iterator, map(itemgetter(0), ranked))
    ready = {}
    place = 0
    for (_, order), value in zip(ranked, values):
        ready[order] = value
        while place in ready:
            yield ready.pop(place)
            place += 1


def extract(iterable, indices, *, monotonic=False):
    iterator = iter(iterable)
    indices = iter(indices)
    if monotonic:
        return _extract_monotonic(iterator, indices)
    ranked = sorted(zip(indices, count()))
    if ranked and ranked[0][0] < 0:
        raise ValueError('Indices must be non-negative')
    return _extract_buffered(iterator, ranked)


class serialize:
    __slots__ = ('_iterator', '_lock')

    def __init__(self, iterable):
        self._iterator = iter(iterable)
        self._lock = Lock()

    def __iter__(self):
        return self

    def __next__(self):
        with self._lock:
            return next(self._iterator)

    def send(self, value, /):
        with self._lock:
            return self._iterator.send(value)

    def throw(self, *args):
        with self._lock:
            return self._iterator.throw(*args)

    def close(self):
        with self._lock:
            return self._iterator.close()


def synchronized(func):
    @wraps(func)
    def serialized(*args, **kwargs):
        return serialize(func(*args, **kwargs))

    return serialized


class _concurrent_tee:
    # link is [value, following link]; the link after the last value read
    # from the shared iterator is [None, None].
    __slots__ = ('iterator', 'link', 'lock')

    def __init__(self, iterable):
        if isinstance(iterable, _concurrent_tee):
            self.iterator = iterable.iterator
            self.link = iterable.link
            self.lock = iterable.lock
        else:
            self.iterator = iter(iterable)
            self.link = [None, None]
            self.lock = Lock()

    def __iter__(self):
        return self

    def __next__(self):
        link = self.link
        if link[1] is None:
            with self.lock:
                if link[1] is None:
                    link[0] = next(self.iterator)
                    link[1] = [None, None]
        value, self.link = link
        return value


def concurrent_tee(iterable, n=2):
    if n < 0:
        raise ValueError
    if n == 0:
        return ()
    first = _concurrent_tee(iterable)
    return (first, *(_concurrent_tee(first) for _ in range(n - 1)))


def subfactorial(n):
    if n < 0:
        raise ValueError
    result = 1
    for i in range(1, n + 1):
        result = result * i + (-1) ** i
    return result


def _full_period_lcg(n):
    """range(n) in the order of a random full-period congruential generator."""
    modulus = 1 << n.bit_length()
    multiplier = randrange(5, modulus, 4) if modulus > 4 else 1
    increment = randrange(1, modulus, 2) if modulus > 1 else 1
    state = randrange(modulus)
    scramble = randrange(modulus)
    for _ in range(modulus):
        index = state ^ scramble
        if index < n:
            yield index
        state = (multiplier * state + increment) % modulus


def _random_ordered_indices(n):
    indices = range(n) if n <= 1024 else _full_period_lcg(n)
    for batch in batched(indices, 1024):
        batch = list(batch)
        shuffle(batch)
        yield from batch


def random_ordered_range(*args):
    values = range(*args)
    yield from map(values.__getitem__, _random_ordered_indices(len(values)))
