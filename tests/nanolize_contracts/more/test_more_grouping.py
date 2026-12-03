import pytest

import more_itertools as mi


def test_chunked_typical_and_edges():
    assert list(mi.chunked([1, 2, 3, 4, 5, 6], 3)) == [[1, 2, 3], [4, 5, 6]]
    assert list(mi.chunked(iter(range(1, 9)), 3)) == [
        [1, 2, 3],
        [4, 5, 6],
        [7, 8],
    ]
    assert list(mi.chunked([], 3)) == []
    assert list(mi.chunked('abc', None)) == [['a', 'b', 'c']]
    assert list(mi.chunked('abc', 1)) == [['a'], ['b'], ['c']]


def test_chunked_strict_and_rejections():
    assert list(mi.chunked('abcd', 2, strict=True)) == [
        ['a', 'b'],
        ['c', 'd'],
    ]
    it = mi.chunked('abc', 2, strict=True)
    assert next(it) == ['a', 'b']
    with pytest.raises(ValueError, match='iterable is not divisible by n'):
        next(it)
    with pytest.raises(ValueError, match='n must be at least 0'):
        mi.chunked('abc', -1)
    with pytest.raises(ValueError, match='n must not be None'):
        mi.chunked('abc', None, strict=True)


def test_sliced_keeps_sequence_type():
    assert list(mi.sliced((1, 2, 3, 4, 5, 6, 7, 8), 3)) == [
        (1, 2, 3),
        (4, 5, 6),
        (7, 8),
    ]
    assert list(mi.sliced('abcdef', 2)) == ['ab', 'cd', 'ef']
    assert list(mi.sliced('', 2)) == []
    assert list(mi.sliced('abcdef', 3, strict=True)) == ['abc', 'def']
    it = mi.sliced('abcde', 2, strict=True)
    assert next(it) == 'ab'
    assert next(it) == 'cd'
    with pytest.raises(ValueError, match='seq is not divisible by n'):
        next(it)


def test_chunked_even_balances_sizes():
    expected = [[1, 2, 3], [4, 5], [6, 7]]
    assert list(mi.chunked_even([1, 2, 3, 4, 5, 6, 7], 3)) == expected
    assert list(mi.chunked_even(iter(range(1, 8)), 3)) == expected
    assert list(mi.chunked_even([], 3)) == []
    assert list(mi.chunked_even('ab', 5)) == [['a', 'b']]
    with pytest.raises(ValueError, match='n must be at least 0'):
        list(mi.chunked_even([1, 2], -1))


def test_ichunked_yields_lazy_sub_iterators():
    chunks = mi.ichunked(iter(range(7)), 3)
    first = next(chunks)
    second = next(chunks)
    assert list(second) == [3, 4, 5]
    assert list(first) == [0, 1, 2]
    assert [list(c) for c in chunks] == [[6]]
    assert list(mi.ichunked([], 3)) == []
    with pytest.raises(ValueError, match='n must be at least 0'):
        list(mi.ichunked([1], -1))


def test_split_at_variants():
    assert list(mi.split_at('abcdcba', lambda x: x == 'b')) == [
        ['a'],
        ['c', 'd', 'c'],
        ['a'],
    ]
    assert list(mi.split_at(range(10), lambda n: n % 2 == 1)) == [
        [0],
        [2],
        [4],
        [6],
        [8],
        [],
    ]
    odd = lambda n: n % 2 == 1
    assert list(mi.split_at(range(10), odd, maxsplit=2)) == [
        [0],
        [2],
        [4, 5, 6, 7, 8, 9],
    ]
    assert list(mi.split_at('abcdcba', 'b'.__eq__, keep_separator=True)) == [
        ['a'],
        ['b'],
        ['c', 'd', 'c'],
        ['b'],
        ['a'],
    ]
    assert list(mi.split_at([], odd)) == [[]]
    assert list(mi.split_at([1, 2], odd, maxsplit=0)) == [[1, 2]]


def test_split_before_after_when():
    upper = str.isupper
    assert list(mi.split_before('OneTwo', upper)) == [
        ['O', 'n', 'e'],
        ['T', 'w', 'o'],
    ]
    zero3 = lambda n: n % 3 == 0
    assert list(mi.split_before(range(10), zero3, maxsplit=2)) == [
        [0, 1, 2],
        [3, 4, 5],
        [6, 7, 8, 9],
    ]
    assert list(mi.split_before([], zero3)) == []
    assert list(mi.split_after('one1two2', str.isdigit)) == [
        ['o', 'n', 'e', '1'],
        ['t', 'w', 'o', '2'],
    ]
    assert list(mi.split_after(range(10), zero3, maxsplit=2)) == [
        [0],
        [1, 2, 3],
        [4, 5, 6, 7, 8, 9],
    ]
    assert list(mi.split_after([], zero3)) == []
    drop = lambda x, y: x > y
    data = [1, 2, 3, 3, 2, 5, 2, 4, 2]
    assert list(mi.split_when(data, drop)) == [
        [1, 2, 3, 3],
        [2, 5],
        [2, 4],
        [2],
    ]
    assert list(mi.split_when(data, drop, maxsplit=2)) == [
        [1, 2, 3, 3],
        [2, 5],
        [2, 4, 2],
    ]
    assert list(mi.split_when([], drop)) == []
    assert list(mi.split_when([7], drop)) == [[7]]


def test_split_into_sizes():
    assert list(mi.split_into([1, 2, 3, 4, 5, 6], [1, 2, 3])) == [
        [1],
        [2, 3],
        [4, 5, 6],
    ]
    assert list(mi.split_into([1, 2, 3, 4, 5, 6], [2, 3])) == [
        [1, 2],
        [3, 4, 5],
    ]
    assert list(mi.split_into([1, 2, 3, 4], [1, 2, 3, 4])) == [
        [1],
        [2, 3],
        [4],
        [],
    ]
    assert list(mi.split_into(range(1, 8), [2, 3, None])) == [
        [1, 2],
        [3, 4, 5],
        [6, 7],
    ]
    assert list(mi.split_into([1, 2], [])) == []


def test_divide_and_distribute():
    assert [list(p) for p in mi.divide(3, [1, 2, 3, 4, 5, 6, 7])] == [
        [1, 2, 3],
        [4, 5],
        [6, 7],
    ]
    assert [list(p) for p in mi.divide(5, [1, 2, 3])] == [
        [1],
        [2],
        [3],
        [],
        [],
    ]
    assert [list(p) for p in mi.divide(1, iter('ab'))] == [['a', 'b']]
    with pytest.raises(ValueError, match='n must be at least 1'):
        mi.divide(0, [1, 2, 3])
    assert [list(p) for p in mi.distribute(3, [1, 2, 3, 4, 5, 6, 7])] == [
        [1, 4, 7],
        [2, 5],
        [3, 6],
    ]
    assert [list(p) for p in mi.distribute(5, [1, 2, 3])] == [
        [1],
        [2],
        [3],
        [],
        [],
    ]
    with pytest.raises(ValueError, match='n must be at least 1'):
        mi.distribute(0, [1, 2, 3])


def test_constrained_batches():
    words = [b'12345', b'123', b'12345678', b'1', b'1', b'12', b'1']
    assert list(mi.constrained_batches(words, 10)) == [
        (b'12345', b'123'),
        (b'12345678', b'1', b'1'),
        (b'12', b'1'),
    ]
    assert list(mi.constrained_batches(words, 10, max_count=2)) == [
        (b'12345', b'123'),
        (b'12345678', b'1'),
        (b'1', b'12'),
        (b'1',),
    ]
    assert list(mi.constrained_batches([], 10)) == []
    with pytest.raises(ValueError, match='item size exceeds maximum size'):
        list(mi.constrained_batches([b'123456'], 5))
    loose = mi.constrained_batches([b'123456', b'1'], 5, strict=False)
    assert list(loose) == [(b'123456',), (b'1',)]
    with pytest.raises(ValueError, match='maximum size must be greater'):
        list(mi.constrained_batches(words, 0))
    with pytest.raises(ValueError, match='maximum count must be greater'):
        list(mi.constrained_batches(words, 5, max_count=0))


def test_windowed():
    assert list(mi.windowed([1, 2, 3, 4, 5], 3)) == [
        (1, 2, 3),
        (2, 3, 4),
        (3, 4, 5),
    ]
    assert list(mi.windowed([1, 2, 3], 4)) == [(1, 2, 3, None)]
    assert list(mi.windowed([1, 2, 3, 4, 5, 6], 3, fillvalue='!', step=2)) == [
        (1, 2, 3),
        (3, 4, 5),
        (5, 6, '!'),
    ]
    assert list(mi.windowed([], 2)) == []
    with pytest.raises(ValueError, match='n must be > 0'):
        list(mi.windowed([1, 2], -1))
    with pytest.raises(ValueError, match='step must be >= 1'):
        list(mi.windowed([1, 2], 2, step=0))


def test_windowed_complete():
    assert list(mi.windowed_complete(range(5), 3)) == [
        ((), (0, 1, 2), (3, 4)),
        ((0,), (1, 2, 3), (4,)),
        ((0, 1), (2, 3, 4), ()),
    ]
    assert list(mi.windowed_complete('ab', 0)) == [
        ((), (), ('a', 'b')),
        (('a',), (), ('b',)),
        (('a', 'b'), (), ()),
    ]
    with pytest.raises(ValueError, match='n must be >= 0'):
        list(mi.windowed_complete('ab', -1))
    with pytest.raises(ValueError, match=r'n must be <= len\(seq\)'):
        list(mi.windowed_complete('ab', 3))


def test_substrings_and_indexes():
    assert list(mi.substrings('abc')) == [
        ('a',),
        ('b',),
        ('c',),
        ('a', 'b'),
        ('b', 'c'),
        ('a', 'b', 'c'),
    ]
    assert list(mi.substrings([])) == []
    assert list(mi.substrings_indexes('abc')) == [
        ('a', 0, 1),
        ('b', 1, 2),
        ('c', 2, 3),
        ('ab', 0, 2),
        ('bc', 1, 3),
        ('abc', 0, 3),
    ]
    assert list(mi.substrings_indexes('ab', reverse=True)) == [
        ('ab', 0, 2),
        ('a', 0, 1),
        ('b', 1, 2),
    ]


def test_stagger_and_zip_offset():
    assert list(mi.stagger([0, 1, 2, 3])) == [
        (None, 0, 1),
        (0, 1, 2),
        (1, 2, 3),
    ]
    assert list(mi.stagger(range(8), offsets=(0, 2, 4))) == [
        (0, 2, 4),
        (1, 3, 5),
        (2, 4, 6),
        (3, 5, 7),
    ]
    assert list(mi.stagger([0, 1, 2, 3], longest=True, fillvalue='-')) == [
        ('-', 0, 1),
        (0, 1, 2),
        (1, 2, 3),
        (2, 3, '-'),
        (3, '-', '-'),
    ]
    assert list(mi.zip_offset('0123', 'abcdef', offsets=(0, 1))) == [
        ('0', 'b'),
        ('1', 'c'),
        ('2', 'd'),
        ('3', 'e'),
    ]
    pairs = mi.zip_offset('0123', 'abcdef', offsets=(0, 1), longest=True)
    assert list(pairs) == [
        ('0', 'b'),
        ('1', 'c'),
        ('2', 'd'),
        ('3', 'e'),
        (None, 'f'),
    ]
    with pytest.raises(ValueError, match="offsets didn't match"):
        list(mi.zip_offset('0123', 'abcdef', offsets=(0,)))


def test_adjacent_marks_neighbours():
    assert list(mi.adjacent(lambda x: x == 3, range(6))) == [
        (False, 0),
        (False, 1),
        (True, 2),
        (True, 3),
        (True, 4),
        (False, 5),
    ]
    far = mi.adjacent(lambda x: x == 3, range(6), distance=2)
    assert [flag for flag, item in far] == [False] + [True] * 5
    none = mi.adjacent(lambda x: x == 3, range(3), distance=0)
    assert list(none) == [(False, 0), (False, 1), (False, 2)]
    with pytest.raises(ValueError, match='distance must be at least 0'):
        mi.adjacent(bool, range(3), distance=-1)


def test_groupby_transform():
    grouper = mi.groupby_transform('AaaABbBCcA', str.upper, str.lower, list)
    assert list(grouper) == [
        ('A', ['a', 'a', 'a', 'a']),
        ('B', ['b', 'b', 'b']),
        ('C', ['c', 'c']),
        ('A', ['a']),
    ]
    plain = mi.groupby_transform([1, 1, 2])
    assert [(k, list(g)) for k, g in plain] == [(1, [1, 1]), (2, [2])]
    summed = mi.groupby_transform([1, 1, 2, 3], lambda x: x % 2, None, sum)
    assert list(summed) == [(1, 2), (0, 2), (1, 3)]
    assert list(mi.groupby_transform([])) == []


def test_consecutive_groups():
    data = [1, 10, 11, 12, 20, 30, 31, 32, 33, 40]
    assert [list(g) for g in mi.consecutive_groups(data)] == [
        [1],
        [10, 11, 12],
        [20],
        [30, 31, 32, 33],
        [40],
    ]
    letters = mi.consecutive_groups('abcxyzq', ordering=ord)
    assert [''.join(g) for g in letters] == ['abc', 'xyz', 'q']
    assert list(mi.consecutive_groups([])) == []


def test_map_reduce():
    result = mi.map_reduce('abbccc', lambda x: x.upper())
    assert sorted(result.items()) == [
        ('A', ['a']),
        ('B', ['b', 'b']),
        ('C', ['c', 'c', 'c']),
    ]
    counted = mi.map_reduce('abbccc', str.upper, lambda x: 1, sum)
    assert sorted(counted.items()) == [('A', 1), ('B', 2), ('C', 3)]
    with pytest.raises(KeyError):
        counted['D']
    assert dict(mi.map_reduce([], str.upper)) == {}


def test_run_length_round_trip():
    encoded = list(mi.run_length.encode('abbcccdddd'))
    assert encoded == [('a', 1), ('b', 2), ('c', 3), ('d', 4)]
    assert ''.join(mi.run_length.decode(encoded)) == 'abbcccdddd'
    assert list(mi.run_length.encode([])) == []
    assert list(mi.run_length.decode([('x', 0), ('y', 2)])) == ['y', 'y']


def test_unzip_and_sort_together():
    letters, numbers = mi.unzip([('a', 1), ('b', 2), ('c', 3), ('d', 4)])
    assert list(numbers) == [1, 2, 3, 4]
    assert list(letters) == ['a', 'b', 'c', 'd']
    assert mi.unzip([]) == ()
    iterables = [(4, 3, 2, 1), ('a', 'b', 'c', 'd')]
    assert mi.sort_together(iterables) == [(1, 2, 3, 4), ('d', 'c', 'b', 'a')]
    names = [(3, 1, 2), (0, 1, 0), ('c', 'b', 'a')]
    assert mi.sort_together(names, key_list=(1, 2)) == [
        (2, 3, 1),
        (0, 0, 1),
        ('a', 'c', 'b'),
    ]
    assert mi.sort_together(iterables, reverse=True) == [
        (4, 3, 2, 1),
        ('a', 'b', 'c', 'd'),
    ]
    total = lambda x, y: x * y
    assert mi.sort_together([(1, 2, 3), (3, 1, 1)], (0, 1), key=total) == [
        (2, 1, 3),
        (1, 3, 1),
    ]
    assert mi.sort_together([(2, 1, 3), 'ab']) == [(1, 2), ('b', 'a')]
    with pytest.raises(ValueError):
        mi.sort_together([(2, 1, 3), 'ab'], strict=True)
