import cmath
from fractions import Fraction

import pytest

import more_itertools as mi


def test_first_last_nth_or_last():
    assert mi.first([0, 1, 2, 3]) == 0
    assert mi.first([], 'some default') == 'some default'
    with pytest.raises(ValueError, match='first.. was called on an empty'):
        mi.first([])
    assert mi.last([0, 1, 2, 3]) == 3
    assert mi.last(iter('xyz')) == 'z'
    assert mi.last([], 'some default') == 'some default'
    with pytest.raises(ValueError, match='last.. was called on an empty'):
        mi.last(iter([]))
    assert mi.nth_or_last([0, 1, 2, 3], 2) == 2
    assert mi.nth_or_last([0, 1], 2) == 1
    assert mi.nth_or_last([], 0, 'some default') == 'some default'
    with pytest.raises(ValueError):
        mi.nth_or_last([], 0)


def test_one_and_only():
    assert mi.one(['val']) == 'val'
    with pytest.raises(ValueError, match='too few items in iterable'):
        mi.one([])
    with pytest.raises(IndexError):
        mi.one([], too_short=IndexError)
    message = "Expected exactly one item in iterable, but got 'a', 'b'"
    with pytest.raises(ValueError, match=message):
        mi.one(['a', 'b'])
    with pytest.raises(RuntimeError):
        mi.one(iter('ab'), too_long=RuntimeError)
    assert mi.only([]) is None
    assert mi.only([], default='missing') == 'missing'
    assert mi.only([1]) == 1
    with pytest.raises(ValueError, match='but got 1, 2, and perhaps more'):
        mi.only([1, 2, 3])
    with pytest.raises(TypeError):
        mi.only([1, 2], too_long=TypeError)


def test_strictly_n():
    assert list(mi.strictly_n('abc', 3)) == ['a', 'b', 'c']
    it = mi.strictly_n('ab', 3)
    assert [next(it), next(it)] == ['a', 'b']
    with pytest.raises(ValueError):
        next(it)
    it = mi.strictly_n('abcd', 3)
    assert [next(it), next(it), next(it)] == ['a', 'b', 'c']
    with pytest.raises(ValueError):
        next(it)
    seen = []
    short = mi.strictly_n('ab', 4, too_short=seen.append)
    assert list(short) == ['a', 'b']
    assert seen == [2]
    long = mi.strictly_n('abcde', 2, too_long=seen.append)
    assert list(long) == ['a', 'b']
    assert seen == [2, 3]


def test_locate_and_rlocate():
    assert list(mi.locate([0, 1, 1, 0, 1, 0, 0])) == [1, 2, 4]
    assert list(mi.locate(['a', 'b', 'c', 'b'], lambda x: x == 'b')) == [1, 3]
    data = [0, 1, 2, 3, 0, 1, 2, 3]
    pred = lambda *args: args == (1, 2, 3)
    assert list(mi.locate(data, pred=pred, window_size=3)) == [1, 5]
    assert list(mi.locate([])) == []
    with pytest.raises(ValueError, match='window size must be at least 1'):
        list(mi.locate(data, pred, window_size=0))
    assert list(mi.rlocate([0, 1, 1, 0, 1, 0, 0])) == [4, 2, 1]
    assert list(mi.rlocate(iter('abcb'), lambda x: x == 'b')) == [3, 1]
    assert list(mi.rlocate(data, pred=pred, window_size=3)) == [5, 1]
    assert list(mi.rlocate(iter(data), pred, window_size=3)) == [5, 1]


def test_strip_family_and_replace():
    data = (None, False, None, 1, 2, None, 3, False, None)
    falsy = lambda x: x in {None, False, ''}
    assert list(mi.lstrip(data, falsy)) == [1, 2, None, 3, False, None]
    assert list(mi.rstrip(data, falsy)) == [None, False, None, 1, 2, None, 3]
    assert list(mi.strip(data, falsy)) == [1, 2, None, 3]
    assert list(mi.strip([None, None], falsy)) == []
    zero = lambda x: x == 0
    assert list(mi.replace([1, 1, 0, 1, 1, 0, 1, 1], zero, (2, 3))) == [
        1,
        1,
        2,
        3,
        1,
        1,
        2,
        3,
        1,
        1,
    ]
    once = mi.replace([1, 0, 1, 0], zero, [None], count=1)
    assert list(once) == [1, None, 1, 0]
    window = [0, 1, 2, 5, 0, 1, 2, 5]
    is012 = lambda *args: args == (0, 1, 2)
    swapped = mi.replace(window, is012, [3, 4], window_size=3)
    assert list(swapped) == [3, 4, 5, 3, 4, 5]
    with pytest.raises(ValueError, match='window_size must be at least 1'):
        list(mi.replace(window, zero, [], window_size=0))


def test_minmax_argmin_argmax():
    assert mi.minmax([3, 1, 5]) == (1, 5)
    assert mi.minmax(4, 2, 9, 7) == (2, 9)
    assert mi.minmax([5, 30], key=str) == (30, 5)
    assert mi.minmax([], default=(0, 0)) == (0, 0)
    assert mi.minmax(iter([7])) == (7, 7)
    with pytest.raises(ValueError, match='argument is an empty iterable'):
        mi.minmax([])
    assert mi.argmin('efghabcdijkl') == 4
    assert mi.argmin([3, 2, 1, 0, 4, 2, 1, 0]) == 3
    assert mi.argmin([35, 30, 10, 9, 1], key=lambda x: (x - 10) ** 2) == 2
    assert mi.argmax('abcdefghabcd') == 7
    assert mi.argmax([0, 1, 2, 3, 3, 2, 1, 0]) == 3
    assert mi.argmax([1, -5, 2], key=abs) == 1
    with pytest.raises(ValueError):
        mi.argmin([])


def test_summaries():
    assert mi.ilen(x for x in range(1000) if x % 3 == 0) == 334
    assert mi.ilen([]) == 0
    assert mi.all_unique('ABCB') is False
    assert mi.all_unique('ABCb') is True
    assert mi.all_unique('ABCb', str.lower) is False
    assert mi.all_unique([[1], [2], [1]]) is False
    assert mi.all_unique([]) is True
    assert mi.exactly_n([True, True, False], 2) is True
    assert mi.exactly_n([True, True, False], 1) is False
    assert mi.exactly_n([0, 1, 2, 3, 4, 5], 3, lambda x: x < 3) is True
    assert mi.exactly_n([], 0) is True
    assert mi.is_sorted(['1', '2', '3', '4', '5'], key=int) is True
    assert mi.is_sorted([5, 4, 3, 1, 2], reverse=True) is False
    assert mi.is_sorted([1, 2, 2]) is True
    assert mi.is_sorted([1, 2, 2], strict=True) is False
    assert mi.is_sorted([3, 2, 2], reverse=True, strict=True) is False
    assert mi.is_sorted([]) is True
    assert mi.iequals('abc', ['a', 'b', 'c'], ('a', 'b', 'c')) is True
    assert mi.iequals('abc', 'acb') is False
    assert mi.iequals('abc', 'abcd') is False
    assert mi.iequals() is True
    prefix = mi.longest_common_prefix(['abcd', 'abc', 'abf'])
    assert list(prefix) == ['a', 'b']
    assert list(mi.longest_common_prefix(['xy', 'ab'])) == []
    assert list(mi.difference([0, 1, 3, 6, 10])) == [0, 1, 2, 3, 4]
    assert list(mi.difference([1, 2, 6, 24], lambda x, y: x // y)) == [
        1,
        2,
        3,
        4,
    ]
    assert list(mi.difference([10, 11, 13, 16], initial=10)) == [1, 2, 3]
    assert list(mi.difference([])) == []


def test_uniqueness_helpers():
    assert mi.unique_to_each({'A', 'B'}, {'B', 'C'}, {'B', 'D'}) == [
        ['A'],
        ['C'],
        ['D'],
    ]
    assert mi.unique_to_each('mississippi', 'missouri') == [
        ['p', 'p'],
        ['o', 'u', 'r'],
    ]
    assert list(mi.unique_in_window([0, 1, 0, 2, 3, 0], 3)) == [0, 1, 2, 3, 0]
    lower = mi.unique_in_window('aAbBA', 2, key=str.lower)
    assert list(lower) == ['a', 'b', 'A']
    with pytest.raises(ValueError, match='n must be greater than 0'):
        list(mi.unique_in_window([1], 0))
    assert list(mi.duplicates_everseen('mississippi')) == [
        's',
        'i',
        's',
        's',
        'i',
        'p',
        'i',
    ]
    assert list(mi.duplicates_everseen('AaaBb', str.lower)) == ['a', 'a', 'b']
    assert list(mi.duplicates_justseen('mississippi')) == ['s', 's', 'p']
    assert list(mi.duplicates_justseen('AaaBb', str.lower)) == ['a', 'a', 'b']
    assert list(mi.classify_unique('otto')) == [
        ('o', True, True),
        ('t', True, True),
        ('t', False, False),
        ('o', True, False),
    ]
    assert list(mi.extract('abcdefghijklmnop', [7, 4, 11, 11, 14])) == [
        'h',
        'e',
        'l',
        'l',
        'o',
    ]
    assert list(mi.extract('abcdef', iter([0, 0, 3]), monotonic=True)) == [
        'a',
        'a',
        'd',
    ]
    with pytest.raises(ValueError, match='Indices must be non-negative'):
        mi.extract('abc', [-1])
    with pytest.raises(IndexError):
        list(mi.extract('abc', [5]))
    with pytest.raises(ValueError, match='Invalid index: 0'):
        list(mi.extract('abc', [2, 0], monotonic=True))


def test_indexed_combinatorics_round_trip():
    assert mi.nth_product(8, range(2), range(2), range(2), range(2)) == (
        1,
        0,
        0,
        0,
    )
    assert mi.nth_product(-1, 'ab', repeat=2) == ('b', 'b')
    with pytest.raises(IndexError):
        mi.nth_product(4, 'ab', repeat=2)
    assert mi.nth_permutation([3, 2, 1], 3, 5) == (1, 2, 3)
    assert mi.nth_permutation('ghijk', 2, 5) == ('h', 'i')
    with pytest.raises(IndexError):
        mi.nth_permutation('abc', 3, 6)
    assert mi.nth_combination_with_replacement(range(5), 3, 5) == (0, 1, 1)
    with pytest.raises(IndexError):
        mi.nth_combination_with_replacement(range(2), 2, 3)
    assert mi.product_index([8, 2], range(10), range(5)) == 42
    with pytest.raises(ValueError):
        mi.product_index([8, 9], range(10), range(5))
    assert mi.combination_index('adf', 'abcdefg') == 10
    with pytest.raises(ValueError, match='is not a combination of iterable'):
        mi.combination_index('ax', 'abc')
    assert mi.combination_with_replacement_index('adf', 'abcdefg') == 20
    with pytest.raises(ValueError, match='combination with replacement'):
        mi.combination_with_replacement_index('ax', 'abc')
    assert mi.permutation_index([1, 3, 2], range(5)) == 19
    with pytest.raises(ValueError):
        mi.permutation_index([1, 9], range(5))


def test_generated_combinatorics():
    assert sorted(mi.distinct_permutations([1, 0, 1])) == [
        (0, 1, 1),
        (1, 0, 1),
        (1, 1, 0),
    ]
    assert list(mi.distinct_permutations([1, 0, 1], 2)) == [
        (0, 1),
        (1, 0),
        (1, 1),
    ]
    assert list(mi.distinct_permutations([], 0)) == [()]
    assert list(mi.distinct_permutations([1, 2], 3)) == []
    assert list(mi.distinct_combinations([0, 0, 1], 2)) == [(0, 0), (0, 1)]
    assert list(mi.distinct_combinations([0, 0, 1], 0)) == [()]
    with pytest.raises(ValueError, match='r must be non-negative'):
        list(mi.distinct_combinations([0, 0, 1], -1))
    assert sorted(mi.derangements(range(3))) == [(1, 2, 0), (2, 0, 1)]
    assert list(mi.derangements([7])) == []
    assert list(mi.derangements([])) == [()]
    assert list(mi.partitions('abc')) == [
        [['a', 'b', 'c']],
        [['a'], ['b', 'c']],
        [['a', 'b'], ['c']],
        [['a'], ['b'], ['c']],
    ]
    assert list(mi.partitions([])) == [[[]]]
    assert list(mi.set_partitions('abc', 2)) == [
        [['a'], ['b', 'c']],
        [['a', 'b'], ['c']],
        [['b'], ['a', 'c']],
    ]
    assert mi.ilen(mi.set_partitions('abcd')) == 15
    assert list(mi.set_partitions('abc', 2, min_size=2)) == []
    singles = mi.set_partitions('abc', max_size=1)
    assert list(singles) == [[['a'], ['b'], ['c']]]
    with pytest.raises(ValueError, match="Can't partition in a negative"):
        list(mi.set_partitions('abc', 0))
    assert list(mi.gray_product('AB', 'CD')) == [
        ('A', 'C'),
        ('B', 'C'),
        ('B', 'D'),
        ('A', 'D'),
    ]
    with pytest.raises(ValueError, match='two or more items'):
        list(mi.gray_product('A', 'CD'))
    assert list(mi.partial_product('AB', 'C', 'DEF')) == [
        ('A', 'C', 'D'),
        ('B', 'C', 'D'),
        ('B', 'C', 'E'),
        ('B', 'C', 'F'),
    ]
    assert list(mi.partial_product('AB', [])) == []
    assert list(mi.circular_shifts(range(4))) == [
        (0, 1, 2, 3),
        (1, 2, 3, 0),
        (2, 3, 0, 1),
        (3, 0, 1, 2),
    ]
    assert list(mi.circular_shifts('abc', steps=-1)) == [
        ('a', 'b', 'c'),
        ('c', 'a', 'b'),
        ('b', 'c', 'a'),
    ]
    with pytest.raises(ValueError, match='Steps should be a non-zero'):
        list(mi.circular_shifts('abc', steps=0))
    subsets = list(mi.powerset_of_sets([1, 1, 0]))
    assert subsets == [set(), {1}, {0}, {0, 1}]
    frozen = list(mi.powerset_of_sets([1], baseset=frozenset))
    assert frozen == [frozenset(), frozenset({1})]
    assert isinstance(frozen[1], frozenset)
    assert list(mi.outer_product(lambda x, y: x * y, [1, 2], [3, 4, 5])) == [
        (3, 4, 5),
        (6, 8, 10),
    ]


def test_math_routines():
    assert [mi.subfactorial(n) for n in range(8)] == [
        1,
        0,
        1,
        2,
        9,
        44,
        265,
        1854,
    ]
    with pytest.raises(ValueError):
        mi.subfactorial(-1)
    assert [mi.nth_prime(n) for n in (0, 1, 5, 100)] == [2, 3, 13, 547]
    assert mi.nth_prime(100, approximate=True) == 547
    with pytest.raises(ValueError):
        mi.nth_prime(-1)
    xarr = [1, 2 - 1j, -1j, -1 + 2j]
    freq = [2, -2 - 2j, -2j, 4 + 4j]
    out = list(mi.dft(xarr))
    assert len(out) == 4
    assert all(cmath.isclose(a, b, abs_tol=1e-9) for a, b in zip(out, freq))
    back = list(mi.idft(freq))
    assert len(back) == 4
    assert all(cmath.isclose(a, b, abs_tol=1e-9) for a, b in zip(back, xarr))
    assert list(mi.dft([])) == []
    half = list(mi.dft([Fraction(1, 2), 1.5]))
    assert len(half) == 2
    assert cmath.isclose(half[0], 2, abs_tol=1e-9)
    assert cmath.isclose(half[1], -1, abs_tol=1e-9)


def test_random_ordered_range_is_a_permutation():
    values = list(mi.random_ordered_range(2, 20, 3))
    assert sorted(values) == [2, 5, 8, 11, 14, 17]
    assert list(mi.random_ordered_range(0)) == []
    assert list(mi.random_ordered_range(1)) == [0]
    big = list(mi.random_ordered_range(1500))
    assert len(big) == 1500
    assert sorted(big) == list(range(1500))


def test_sample_sizes_and_rejections():
    data = list(range(10))
    picked = mi.sample(iter(data), 4)
    assert len(picked) == 4
    assert len(set(picked)) == 4
    assert set(picked) <= set(data)
    assert mi.sample(data, 0) == []
    assert sorted(mi.sample(data, 20)) == data
    assert sorted(mi.sample('ab', 2, weights=[1.0, 2.0])) == ['a', 'b']
    counted = mi.sample('ab', 5, counts=[2, 3])
    assert sorted(counted) == ['a', 'a', 'b', 'b', 'b']
    with pytest.raises(ValueError, match='Sample larger than population'):
        mi.sample(data, 20, strict=True)
    with pytest.raises(ValueError, match='k must be non-negative'):
        mi.sample(data, -1)
    with pytest.raises(TypeError, match='mutually exclusive'):
        mi.sample('ab', 1, weights=[1, 1], counts=[1, 1])
