import pickle

import pytest

import more_itertools as mi


def test_peekable_peek_does_not_advance():
    p = mi.peekable(['a', 'b'])
    assert p.peek() == 'a'
    assert p.peek() == 'a'
    assert list(getattr(p, "_cache")) == ['a']
    assert next(p) == 'a'
    assert next(p) == 'b'
    assert p.peek('gone') == 'gone'
    with pytest.raises(StopIteration):
        p.peek()
    with pytest.raises(StopIteration):
        next(p)


def test_peekable_truthiness_follows_remaining_items():
    p = mi.peekable(iter([0]))
    assert bool(p) is True
    assert next(p) == 0
    assert bool(p) is False
    assert bool(mi.peekable([])) is False


def test_peekable_prepend_sequence():
    p = mi.peekable([1, 2, 3])
    p.prepend(10, 11, 12)
    assert next(p) == 10
    assert p.peek() == 11
    assert list(p) == [11, 12, 1, 2, 3]
    p.prepend(7)
    assert bool(p) is True
    assert list(p) == [7]


def test_peekable_indexing_and_slicing():
    p = mi.peekable(iter(['a', 'b', 'c', 'd']))
    assert p[0] == 'a'
    assert p[1] == 'b'
    assert p[-1] == 'd'
    assert p[1:3] == ['b', 'c']
    assert p[::-2] == ['d', 'b']
    assert next(p) == 'a'
    assert p[0] == 'b'
    with pytest.raises(IndexError):
        p[10]
    with pytest.raises(ValueError, match='slice step cannot be zero'):
        p[::0]
    assert list(p) == ['b', 'c', 'd']


def test_seekable_seek_and_replay():
    it = mi.seekable(str(n) for n in range(6))
    assert [next(it), next(it), next(it)] == ['0', '1', '2']
    it.seek(0)
    assert [next(it), next(it)] == ['0', '1']
    it.seek(4)
    assert next(it) == '4'
    it.seek(100)
    assert next(it, 'end') == 'end'
    assert list(it.elements()) == ['0', '1', '2', '3', '4', '5']
    it.seek(4)
    assert list(it) == ['4', '5']


def test_seekable_peek_bool_and_relative_seek():
    it = mi.seekable('1234')
    assert bool(it) is True
    assert it.peek() == '1'
    assert next(it) == '1'
    assert list(it) == ['2', '3', '4']
    assert bool(it) is False
    assert it.peek('nope') == 'nope'
    with pytest.raises(StopIteration):
        it.peek()
    it.relative_seek(-2)
    assert it.peek() == '3'
    assert next(it) == '3'
    it.relative_seek(-3)
    assert next(it) == '1'
    it.relative_seek(1)
    assert next(it) == '3'
    assert bool(mi.seekable([])) is False


def test_seekable_maxlen_bounds_cache():
    it = mi.seekable((str(n) for n in range(10)), maxlen=3)
    assert [next(it) for _ in range(5)] == ['0', '1', '2', '3', '4']
    assert list(it.elements()) == ['2', '3', '4']
    assert len(it.elements()) == 3
    assert it.elements()[0] == '2'
    it.seek(0)
    assert [next(it) for _ in range(4)] == ['2', '3', '4', '5']
    unbounded = mi.seekable('ab')
    assert list(unbounded.elements()) == []
    assert next(unbounded) == 'a'
    assert list(unbounded.elements()) == ['a']


def test_spy_returns_head_and_full_iterator():
    head, it = mi.spy('abcdefg')
    assert head == ['a']
    assert list(it) == ['a', 'b', 'c', 'd', 'e', 'f', 'g']
    (first, second), it2 = mi.spy(iter('abc'), 2)
    assert (first, second) == ('a', 'b')
    assert list(it2) == ['a', 'b', 'c']
    head3, it3 = mi.spy([1, 2], 5)
    assert head3 == [1, 2]
    assert list(it3) == [1, 2]
    head4, it4 = mi.spy([], 1)
    assert head4 == []
    assert list(it4) == []


def test_bucket_children_are_independent():
    data = ['a1', 'b1', 'c1', 'a2', 'b2', 'c2', 'b3']
    s = mi.bucket(iter(data), key=lambda x: x[0])
    assert sorted(s) == ['a', 'b', 'c']
    a_items = s['a']
    assert next(a_items) == 'a1'
    assert list(s['b']) == ['b1', 'b2', 'b3']
    assert next(a_items) == 'a2'
    assert list(s['c']) == ['c1', 'c2']
    assert list(s['z']) == []
    assert list(s['b']) == []


def test_bucket_contains_and_validator():
    s = mi.bucket('aAbBcA', key=str.lower)
    assert 'a' in s
    assert 'z' not in s
    assert list(s['a']) == ['a', 'A', 'A']
    assert 'a' not in s
    assert 'b' in s
    v = mi.bucket(iter(range(20)), lambda x: x % 3, lambda k: k in {0, 1})
    assert 2 not in v
    assert list(v[2]) == []
    assert list(v[0])[:3] == [0, 3, 6]
    assert list(v[1]) == [1, 4, 7, 10, 13, 16, 19]


def test_islice_extended_negative_arguments():
    assert list(mi.islice_extended(iter('abcdefgh'), -4, -1)) == [
        'e',
        'f',
        'g',
    ]
    assert list(mi.islice_extended(range(10), 3)) == [0, 1, 2]
    assert list(mi.islice_extended(range(10), 2, None, 3)) == [2, 5, 8]
    assert list(mi.islice_extended(range(10), None, None, -3)) == [9, 6, 3, 0]
    assert list(mi.islice_extended(range(10), -2, 2, -2)) == [8, 6, 4]
    assert list(mi.islice_extended(range(3))) == [0, 1, 2]
    assert list(mi.islice_extended([], -3, None)) == []
    with pytest.raises(ValueError, match='non-zero integer or None'):
        list(mi.islice_extended(range(3), 0, 3, 0))


def test_islice_extended_slice_notation():
    it = mi.islice_extended(iter(range(20)))[10:20:2]
    assert next(it) == 10
    assert list(it) == [12, 14, 16, 18]
    assert list(mi.islice_extended(range(6))[-2:]) == [4, 5]
    assert list(mi.islice_extended(range(6))[::-1][:2]) == [5, 4]
    with pytest.raises(TypeError, match='argument must be a slice'):
        mi.islice_extended(range(6))[2]


def test_numeric_range_values_and_length():
    assert list(mi.numeric_range(3.5)) == [0.0, 1.0, 2.0, 3.0]
    assert list(mi.numeric_range(1, 3, 0.5)) == [1, 1.5, 2.0, 2.5]
    assert list(mi.numeric_range(3, -1, -1.0)) == [3, 2.0, 1.0, 0.0]
    assert len(mi.numeric_range(1, 3, 0.5)) == 4
    assert len(mi.numeric_range(3, 1)) == 0
    assert list(mi.numeric_range(3, 1)) == []
    assert bool(mi.numeric_range(1)) is True
    assert bool(mi.numeric_range(0)) is False
    assert list(reversed(mi.numeric_range(1, 3, 0.5))) == [2.5, 2.0, 1.5, 1]


def test_numeric_range_argument_errors():
    with pytest.raises(TypeError, match='expected at least 1 argument, got 0'):
        mi.numeric_range()
    with pytest.raises(TypeError, match='at most 3 arguments, got 4'):
        mi.numeric_range(1, 2, 3, 4)
    with pytest.raises(ValueError, match='arg 3 must not be zero'):
        mi.numeric_range(1, 2, 0)


def test_numeric_range_sequence_protocol():
    r = mi.numeric_range(1, 3, 0.5)
    assert r[0] == 1
    assert r[-1] == 2.5
    assert list(r[1:3]) == [1.5, 2.0]
    assert list(r[::-1]) == [2.5, 2.0, 1.5, 1]
    assert 1.5 in r
    assert 1.25 not in r
    assert 3 not in r
    assert r.count(2.0) == 1
    assert r.count(7) == 0
    assert r.index(2.5) == 3
    with pytest.raises(ValueError, match='7 is not in numeric range'):
        r.index(7)
    with pytest.raises(IndexError, match='index out of range'):
        r[4]
    with pytest.raises(TypeError, match='integers or slices, not str'):
        r['a']


def test_numeric_range_equality_hash_repr_pickle():
    a = mi.numeric_range(0, 10, 3)
    b = mi.numeric_range(0, 12, 3)
    assert a == b
    assert hash(a) == hash(b)
    assert a != mi.numeric_range(0, 13, 3)
    assert mi.numeric_range(5, 5) == mi.numeric_range(9, 2)
    assert a != [0, 3, 6, 9]
    assert repr(mi.numeric_range(1.5, 4.0)) == 'numeric_range(1.5, 4.0)'
    assert repr(a) == 'numeric_range(0, 10, 3)'
    assert repr(mi.numeric_range(4)) == 'numeric_range(0, 4)'
    copy = pickle.loads(pickle.dumps(a))
    assert copy == a
    assert list(copy) == [0, 3, 6, 9]
    assert a.__reduce__() == (mi.numeric_range, (0, 10, 3))


def test_sequence_view_tracks_target():
    target = ['0', '1', '2']
    view = mi.SequenceView(target)
    assert len(view) == 3
    assert view[1] == '1'
    assert view[1:] == ['1', '2']
    assert repr(view) == "SequenceView(['0', '1', '2'])"
    target.append('3')
    assert len(view) == 4
    assert view[-1] == '3'
    assert list(view) == ['0', '1', '2', '3']
    assert view.index('2') == 2
    with pytest.raises(IndexError):
        view[9]
    with pytest.raises(TypeError):
        mi.SequenceView({1, 2})
    with pytest.raises(TypeError):
        mi.SequenceView(iter('abc'))


def test_sized_iterator_and_countable():
    sized = mi.sized_iterator(map(str, range(5)), 5)
    assert len(sized) == 5
    assert next(sized) == '0'
    assert len(sized) == 5
    assert list(sized) == ['1', '2', '3', '4']
    with pytest.raises(StopIteration):
        next(sized)
    counted = mi.countable(map(str, range(4)))
    assert (next(counted), next(counted)) == ('0', '1')
    assert list(counted) == ['2', '3']
    with pytest.raises(StopIteration):
        next(counted)


def test_always_reversible_and_mark_ends():
    assert list(mi.always_reversible(x for x in range(3))) == [2, 1, 0]
    assert list(mi.always_reversible([1, 2, 3])) == [3, 2, 1]
    assert list(mi.always_reversible(iter([]))) == []
    assert list(mi.mark_ends('ABC')) == [
        (True, False, 'A'),
        (False, False, 'B'),
        (False, True, 'C'),
    ]
    assert list(mi.mark_ends('A')) == [(True, True, 'A')]
    assert list(mi.mark_ends([])) == []
