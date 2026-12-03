import random
from bisect import bisect_left, insort
from collections import deque
from dataclasses import dataclass
from functools import reduce
from heapq import heappush, heappushpop
from itertools import (
    accumulate,
    chain,
    combinations,
    compress,
    count,
    cycle,
    filterfalse,
    groupby,
    islice,
    pairwise as _pairwise,
    product,
    repeat,
    starmap,
    takewhile,
    tee,
    zip_longest,
)
from math import comb, gcd, isqrt, prod
from operator import eq, gt, index as _index, itemgetter, lt, mul, truediv
from random import choice, randrange, sample, shuffle
from sys import hexversion

__all__ = (
    'Stats all_equal batched before_and_after consume convolve dotproduct '
    'factor first_true flatten grouper is_prime iter_except iter_index loops '
    'matmul multinomial ncycles nth nth_combination pad_none padnone pairwise '
    'partition polynomial_derivative polynomial_eval polynomial_from_roots '
    'powerset prepend quantify random_combination '
    'random_combination_with_replacement random_derangement '
    'random_permutation random_product repeatfunc reshape roundrobin '
    'running_max running_mean running_median running_min running_statistics '
    'sieve sliding_window subslices sum_of_squares tabulate tail take totient '
    'transpose triplewise unique unique_everseen unique_justseen'
).split()

_marker = object()


def take(n, iterable):
    return list(islice(iterable, n))


def tabulate(function, start=0):
    return map(function, count(start))


def tail(n, iterable):
    try:
        skip = max(0, len(iterable) - n)
    except TypeError:
        return iter(deque(iterable, maxlen=n))
    return islice(iterable, skip, None)


def consume(iterator, n=None):
    if n is None:
        deque(iterator, maxlen=0)
    else:
        next(islice(iterator, n, n), None)


def nth(iterable, n, default=None):
    return next(islice(iterable, n, None), default)


def all_equal(iterable, key=None):
    groups = groupby(iterable, key)
    for _ in groups:
        return next(groups, _marker) is _marker
    return True


def quantify(iterable, pred=bool):
    return sum(map(pred, iterable))


def pad_none(iterable):
    return chain(iterable, repeat(None))


padnone = pad_none


def ncycles(iterable, n):
    return chain.from_iterable(repeat(tuple(iterable), n))


def dotproduct(vec1, vec2):
    return sum(map(mul, vec1, vec2))


try:
    from math import sumprod as _sumprod
except ImportError:
    _sumprod = dotproduct


def flatten(list_of_lists):
    return chain.from_iterable(list_of_lists)


def repeatfunc(function, times=None, *args):
    return starmap(
        function, repeat(args) if times is None else repeat(args, times)
    )


def pairwise(iterable):
    return _pairwise(iterable)


def grouper(iterable, n, incomplete='fill', fillvalue=None):
    shared = [iter(iterable)] * n
    if incomplete == 'fill':
        return zip_longest(*shared, fillvalue=fillvalue)
    if incomplete == 'strict':
        return zip(*shared, strict=True)
    if incomplete == 'ignore':
        return zip(*shared)
    raise ValueError('Expected fill, strict, or ignore')


def roundrobin(*iterables):
    live = map(iter, iterables)
    for remaining in range(len(iterables), 0, -1):
        live = cycle(islice(live, remaining))
        yield from map(next, live)


def partition(pred, iterable):
    if pred is None:
        pred = bool
    source = iter(iterable)
    falses = deque()
    trues = deque()

    def side(own):
        while True:
            while own:
                yield own.popleft()
            for item in source:
                (trues if pred(item) else falses).append(item)
                break
            else:
                return

    return side(falses), side(trues)


def powerset(iterable):
    pool = list(iterable)
    return chain.from_iterable(
        map(combinations, repeat(pool), range(len(pool) + 1))
    )


def unique_everseen(iterable, key=None):
    seen = set()
    if key is None:
        for item in filterfalse(seen.__contains__, iterable):
            seen.add(item)
            yield item
        return
    for item in iterable:
        k = key(item)
        if k not in seen:
            seen.add(k)
            yield item


def unique_justseen(iterable, key=None):
    if key is None:
        return map(itemgetter(0), groupby(iterable))
    return map(next, map(itemgetter(1), groupby(iterable, key)))


def unique(iterable, key=None, reverse=False):
    return unique_justseen(sorted(iterable, key=key, reverse=reverse), key=key)


def iter_except(function, exception, first=None):
    try:
        if first is not None:
            yield first()
        while True:
            yield function()
    except exception:
        pass


def first_true(iterable, default=None, pred=None):
    return next(filter(pred, iterable), default)


def random_product(*iterables, repeat=1):
    return tuple(choice(pool) for pool in [tuple(it) for it in iterables] * repeat)


def random_permutation(iterable, r=None):
    pool = tuple(iterable)
    return tuple(sample(pool, len(pool) if r is None else r))


def random_combination(iterable, r):
    pool = tuple(iterable)
    return tuple(pool[i] for i in sorted(sample(range(len(pool)), r)))


def random_combination_with_replacement(iterable, r):
    pool = tuple(iterable)
    size = len(pool)
    return tuple(pool[i] for i in sorted(randrange(size) for _ in range(r)))


def nth_combination(iterable, r, index):
    pool = tuple(iterable)
    size = len(pool)
    total = comb(size, r)
    if index < 0:
        index += total
    if not 0 <= index < total:
        raise IndexError
    picked = []
    pos = 0
    for left in range(r - 1, -1, -1):
        # `ways` combinations start with pool[pos] and need `left` more items.
        while (ways := comb(size - pos - 1, left)) <= index:
            index -= ways
            pos += 1
        picked.append(pool[pos])
        pos += 1
    return tuple(picked)


def prepend(value, iterable):
    return chain([value], iterable)


def convolve(signal, kernel):
    taps = tuple(kernel)[::-1]
    size = len(taps)
    window = deque(repeat(0, size), maxlen=size)
    for value in chain(signal, repeat(0, size - 1)):
        window.append(value)
        yield _sumprod(taps, window)


def before_and_after(predicate, it):
    # `rest` advances with `head`, so it resumes at the first failing item.
    head, rest = tee(it)
    return compress(takewhile(predicate, head), zip(rest)), rest


def triplewise(iterable):
    return sliding_window(iterable, 3)


def _deque_windows(iterable, n):
    source = iter(iterable)
    window = deque(islice(source, n - 1), maxlen=n)
    for item in source:
        window.append(item)
        yield tuple(window)


def sliding_window(iterable, n):
    if n > 20:
        return _deque_windows(iterable, n)
    if n == 2:
        return pairwise(iterable)
    if n < 1:
        raise ValueError(f'n should be at least one, not {n}')
    copies = tee(iterable, n)
    for offset, copy in enumerate(copies):
        consume(copy, offset)
    return zip(*copies)


def subslices(iterable):
    seq = list(iterable)
    return (seq[i:j] for i, j in combinations(range(len(seq) + 1), 2))


def polynomial_from_roots(roots):
    return reduce(
        lambda poly, root: list(convolve(poly, (1, -root))), roots, [1]
    )


def iter_index(iterable, value, start=0, stop=None):
    find = getattr(iterable, 'index', None)
    if find is None:
        for i, item in enumerate(islice(iterable, start, stop), start):
            if item is value or item == value:
                yield i
        return
    if stop is None:
        stop = len(iterable)
    try:
        while True:
            yield (start := find(value, start, stop))
            start += 1
    except ValueError:
        pass


def sieve(n):
    if n > 2:
        yield 2
    odd_prime = bytearray((0, 1)) * (n // 2)
    for p in range(3, isqrt(n) + 1, 2):
        if odd_prime[p]:
            multiples = range(p * p, n, 2 * p)
            odd_prime[p * p : n : 2 * p] = bytes(len(multiples))
    yield from iter_index(odd_prime, 1, 3)


if hexversion >= 0x30D00A2:
    from itertools import batched as _itertools_batched

    def batched(iterable, n, *, strict=False):
        return _itertools_batched(iterable, n, strict=strict)

else:

    def batched(iterable, n, *, strict=False):
        if n < 1:
            raise ValueError('n must be at least one')
        source = iter(iterable)
        while batch := tuple(islice(source, n)):
            if strict and len(batch) != n:
                raise ValueError('batched(): incomplete batch')
            yield batch


def transpose(matrix):
    return zip(*matrix, strict=True)


def _scalars(tensor):
    stream = iter(tensor)
    while True:
        head = take(1, stream)
        if not head:
            return stream
        stream = chain(head, stream)
        if isinstance(head[0], (str, bytes)):
            return stream
        try:
            iter(head[0])
        except TypeError:
            return stream
        stream = chain.from_iterable(stream)


def reshape(matrix, shape):
    if isinstance(shape, int):
        return batched(chain.from_iterable(matrix), shape)
    first_dim, *dims = shape
    return islice(reduce(batched, reversed(dims), _scalars(matrix)), first_dim)


def matmul(m1, m2):
    return batched(
        starmap(_sumprod, product(m1, transpose(m2))), len(m2[0])
    )


def _pollard_divisor(n):
    for b in range(1, n):
        slow = fast = 2
        divisor = 1
        while divisor == 1:
            slow = (slow * slow + b) % n
            for _ in 1, 2:
                fast = (fast * fast + b) % n
            divisor = gcd(slow - fast, n)
        if divisor != n:
            return divisor
    raise ValueError('prime or under 5')


_small_primes = tuple(sieve(211))


def factor(n):
    if n < 2:
        return
    for p in _small_primes:
        while n % p == 0:
            yield p
            n //= p
    large = []
    pending = [n] if n > 1 else []
    while pending:
        m = pending.pop()
        if m < 211**2 or is_prime(m):
            large.append(m)
        else:
            divisor = _pollard_divisor(m)
            pending += divisor, m // divisor
    yield from sorted(large)


def polynomial_eval(coefficients, x):
    degree = len(coefficients) - 1
    if degree < 0:
        return type(x)(0)
    return _sumprod(coefficients, [x**k for k in range(degree, -1, -1)])


def sum_of_squares(iterable):
    return _sumprod(*tee(iterable))


def polynomial_derivative(coefficients):
    powers = range(len(coefficients) - 1, 0, -1)
    return [c * k for c, k in zip(coefficients, powers)]


def totient(n):
    for p in set(factor(n)):
        n -= n // p
    return n


# Miller-Rabin bases that are conclusive for every n below the bound.
_witnesses = (
    (2047, (2,)),
    (9080191, (31, 73)),
    (4759123141, (2, 7, 61)),
    (1122004669633, (2, 13, 23, 1662803)),
    (2152302898747, (2, 3, 5, 7, 11)),
    (3474749660383, (2, 3, 5, 7, 11, 13)),
    (18446744073709551616, (2, 325, 9375, 28178, 450775, 9780504, 1795265022)),
    (
        3317044064679887385961981,
        (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41),
    ),
)

# A generator of its own, so that seeding `random` does not fix the bases.
_private_randrange = random.Random().randrange


def _passes_miller_rabin(n, base):
    last = n - 1
    twos = (last & -last).bit_length() - 1
    x = pow(base, last >> twos, n)
    if x == 1 or x == last:
        return True
    for _ in range(twos - 1):
        x = x * x % n
        if x == last:
            return True
    return False


def is_prime(n):
    if n < 17:
        return n in {2, 3, 5, 7, 11, 13}
    if gcd(n, 2 * 3 * 5 * 7 * 11 * 13) > 1:
        return False
    for bound, bases in _witnesses:
        if n < bound:
            break
    else:
        bases = (_private_randrange(2, n - 1) for _ in range(64))
    return all(_passes_miller_rabin(n, base) for base in bases)


def loops(n):
    return repeat(None, n)


def multinomial(*counts):
    return prod(map(comb, accumulate(counts), counts))


def _window_size(maxlen):
    maxlen = _index(maxlen)
    if maxlen <= 0:
        raise ValueError('Window size should be positive')
    return maxlen


try:
    from heapq import heappush_max, heappushpop_max
except ImportError:
    heappush_max = None


def _median_max_heap(iterator):
    lower, upper = [], []
    for odd, value in zip(cycle((True, False)), iterator):
        if odd:
            heappush_max(lower, heappushpop(upper, value))
            yield lower[0]
        else:
            heappush(upper, heappushpop_max(lower, value))
            yield (lower[0] + upper[0]) / 2


def _median_negated_heap(iterator):
    """For Python before 3.14, which has no max-heap: the lower half is stored negated."""
    lower, upper = [], []
    for odd, value in zip(cycle((True, False)), iterator):
        if odd:
            heappush(lower, -heappushpop(upper, value))
            yield -lower[0]
        else:
            heappush(upper, -heappushpop(lower, -value))
            yield (upper[0] - lower[0]) / 2


def _windowed_median(iterator, maxlen):
    window = deque()
    ordered = []
    for value in iterator:
        window.append(value)
        insort(ordered, value)
        if len(window) > maxlen:
            del ordered[bisect_left(ordered, window.popleft())]
        middle, odd = divmod(len(ordered), 2)
        yield (
            ordered[middle]
            if odd
            else (ordered[middle - 1] + ordered[middle]) / 2
        )


def running_median(iterable, *, maxlen=None):
    iterator = iter(iterable)
    if maxlen is None:
        if heappush_max:
            return _median_max_heap(iterator)
        return _median_negated_heap(iterator)
    return _windowed_median(iterator, _window_size(maxlen))


def _windowed_mean(iterator, maxlen):
    window = deque()
    total = 0
    for value in iterator:
        window.append(value)
        total += value
        if len(window) > maxlen:
            total -= window.popleft()
        yield total / len(window)


def running_mean(iterable, *, maxlen=None):
    iterator = iter(iterable)
    if maxlen is None:
        return map(truediv, accumulate(iterator), count(1))
    return _windowed_mean(iterator, _window_size(maxlen))


def _windowed_extreme(iterator, maxlen, beats):
    # (index, value) candidates still inside the window, the extreme first.
    candidates = deque()
    for i, value in enumerate(iterator):
        if candidates and candidates[0][0] == i - maxlen:
            candidates.popleft()
        while candidates and beats(value, candidates[-1][1]):
            candidates.pop()
        candidates.append((i, value))
        yield candidates[0][1]


def running_min(iterable, *, maxlen=None):
    iterator = iter(iterable)
    if maxlen is None:
        return accumulate(iterator, func=min)
    return _windowed_extreme(iterator, _window_size(maxlen), lt)


def running_max(iterable, *, maxlen=None):
    iterator = iter(iterable)
    if maxlen is None:
        return accumulate(iterator, func=max)
    return _windowed_extreme(iterator, _window_size(maxlen), gt)


@dataclass(frozen=True, slots=True)
class Stats:
    size: int
    minimum: float
    median: float
    maximum: float
    mean: float


def running_statistics(iterable, *, maxlen=None):
    if maxlen is None:
        sizes = count(1)
    else:
        maxlen = _index(maxlen)
        sizes = chain(range(1, maxlen), repeat(maxlen))
    mins, medians, maxes, means = tee(iterable, 4)
    return map(
        Stats,
        sizes,
        running_min(mins, maxlen=maxlen),
        running_median(medians, maxlen=maxlen),
        running_max(maxes, maxlen=maxlen),
        running_mean(means, maxlen=maxlen),
    )


def random_derangement(iterable):
    pool = tuple(iterable)
    if not pool:
        return ()
    if len(pool) == 1:
        raise IndexError('No derangments to choose from')
    order = list(range(len(pool)))
    while True:
        shuffle(order)
        if not any(map(eq, order, count())):
            return tuple(pool[i] for i in order)
