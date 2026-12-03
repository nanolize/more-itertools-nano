import pytest

import more_itertools as mi
from more_itertools import more


def test_always_iterable():
    assert list(mi.always_iterable((1, 2, 3))) == [1, 2, 3]
    assert list(mi.always_iterable(1)) == [1]
    assert list(mi.always_iterable(None)) == []
    assert list(mi.always_iterable('foo')) == ['foo']
    assert list(mi.always_iterable(b'ab')) == [b'ab']
    assert list(mi.always_iterable('foo', base_type=None)) == ['f', 'o', 'o']
    obj = {'a': 1}
    assert list(mi.always_iterable(obj)) == ['a']
    assert list(mi.always_iterable(obj, base_type=dict)) == [{'a': 1}]


def test_side_effect_calls_in_order():
    log = []
    it = mi.side_effect(log.append, iter([1, 2, 3]))
    assert log == []
    assert next(it) == 1
    assert log == [1]
    assert list(it) == [2, 3]
    assert log == [1, 2, 3]
    chunks = []
    marks = []
    out = mi.side_effect(
        chunks.append,
        range(5),
        chunk_size=2,
        before=lambda: marks.append('before'),
        after=lambda: marks.append('after'),
    )
    assert list(out) == [0, 1, 2, 3, 4]
    assert chunks == [[0, 1], [2, 3], [4]]
    assert marks == ['before', 'after']
    marks.clear()
    empty = mi.side_effect(chunks.append, [], after=lambda: marks.append(1))
    assert list(empty) == []
    assert marks == [1]


def test_time_limited_zero_and_negative_limits():
    assert list(mi.time_limited(0, iter(range(5)))) == []
    assert list(mi.time_limited(3600, range(4))) == [0, 1, 2, 3]
    with pytest.raises(ValueError, match='limit_seconds must be positive'):
        mi.time_limited(-0.1, range(4))


def test_callback_iter_collects_calls_and_result():
    def worker(callback=None):
        for n in range(3):
            callback(n, tag='x')
        return 'finished'

    with mi.callback_iter(worker) as it:
        items = list(it)
        assert it.done is True
        assert it.result == 'finished'
    assert items == [
        ((0,), {'tag': 'x'}),
        ((1,), {'tag': 'x'}),
        ((2,), {'tag': 'x'}),
    ]
    assert it.done is True
    assert it.result == 'finished'


def test_callback_iter_custom_keyword_and_failure():
    def worker(progress=None):
        progress('a')
        raise KeyError('boom')

    with mi.callback_iter(worker, callback_kwd='progress') as it:
        assert list(it) == [(('a',), {})]
        assert it.done is True
        with pytest.raises(KeyError):
            it.result


def test_serialize_wraps_generators():
    def echo():
        received = yield 'ready'
        while True:
            received = yield received * 2

    s = mi.serialize(echo())
    assert next(s) == 'ready'
    assert s.send(3) == 6
    assert s.send('ab') == 'abab'
    with pytest.raises(KeyError):
        s.throw(KeyError('stop'))
    with pytest.raises(StopIteration):
        next(s)
    assert s.close() is None
    plain = mi.serialize([1, 2])
    assert list(plain) == [1, 2]
    with pytest.raises(AttributeError):
        plain.send(1)
    with pytest.raises(AttributeError):
        mi.serialize(iter([1])).close()


def test_synchronized_keeps_name_and_values():
    @mi.synchronized
    def numbers(stop, step=1):
        yield from range(0, stop, step)

    it = numbers(6, step=2)
    assert isinstance(it, mi.serialize)
    assert list(it) == [0, 2, 4]
    assert numbers.__name__ == 'numbers'
    assert list(mi.synchronized(reversed)([1, 2])) == [2, 1]


def test_concurrent_tee_copies_are_independent():
    a, b, c = mi.concurrent_tee(iter('xyz'), 3)
    assert next(a) == 'x'
    assert list(b) == ['x', 'y', 'z']
    assert list(a) == ['y', 'z']
    assert list(c) == ['x', 'y', 'z']
    assert len(mi.concurrent_tee('ab')) == 2
    assert mi.concurrent_tee('ab', 0) == ()
    (single,) = mi.concurrent_tee('ab', 1)
    assert list(single) == ['a', 'b']
    with pytest.raises(ValueError):
        mi.concurrent_tee('ab', -1)


def test_consumer_make_decorator_and_with_iter():
    sent = []

    @mi.consumer
    def sink():
        while True:
            sent.append((yield))

    target = sink()
    target.send('first')
    target.send('second')
    assert sent == ['first', 'second']
    chunker = mi.make_decorator(mi.chunked, result_index=0)

    @chunker(2)
    def letters():
        return iter('abcde')

    assert list(letters()) == [['a', 'b'], ['c', 'd'], ['e']]
    truth_filter = mi.make_decorator(filter, result_index=1)

    @truth_filter(lambda x: x > 1)
    def values(limit):
        return range(limit)

    assert list(values(4)) == [2, 3]

    class Resource:
        def __init__(self):
            self.events = []

        def __enter__(self):
            self.events.append('enter')
            return iter('ab')

        def __exit__(self, *exc):
            self.events.append('exit')
            return False

    resource = Resource()
    it = mi.with_iter(resource)
    assert resource.events == []
    assert next(it) == 'a'
    assert resource.events == ['enter']
    assert list(it) == ['b']
    assert resource.events == ['enter', 'exit']


def test_exception_aware_mapping_and_filtering():
    data = ['1', '2', 'three', '4', None]
    assert list(mi.map_except(int, data, ValueError, TypeError)) == [1, 2, 4]
    with pytest.raises(ValueError):
        list(mi.map_except(int, data, TypeError))
    assert list(mi.filter_except(int, data, ValueError, TypeError)) == [
        '1',
        '2',
        '4',
    ]
    with pytest.raises(TypeError):
        list(mi.filter_except(int, data, ValueError))

    def breaks_at(limit):
        for n in range(10):
            if n == limit:
                raise RuntimeError
            yield n

    assert list(mi.iter_suppress(breaks_at(3), RuntimeError)) == [0, 1, 2]
    with pytest.raises(RuntimeError):
        list(mi.iter_suppress(breaks_at(1), KeyError))
    half = lambda s: int(s) if s.isnumeric() else None
    assert list(mi.filter_map(half, ['1', 'a', '0', 'b'])) == [1, 0]
    assert list(mi.map_if(range(-2, 3), lambda x: x > 0, str)) == [
        -2,
        -1,
        0,
        '1',
        '2',
    ]
    signed = mi.map_if([-1, 2], lambda x: x > 0, str, lambda x: -x)
    assert list(signed) == [1, '2']
    adder = lambda a, b: a + b
    rows = [{'a': 1, 'b': 2}, {'a': 40, 'b': 60}]
    assert list(mi.doublestarmap(adder, rows)) == [3, 100]
    with pytest.raises(TypeError):
        list(mi.doublestarmap(adder, [{'a': 1}]))
    with pytest.raises(KeyError, match='oops'):
        more.raise_(KeyError, 'oops')


def test_augmenting_and_combining():
    assert list(mi.intersperse('!', [1, 2, 3])) == [1, '!', 2, '!', 3]
    assert list(mi.intersperse(None, [1, 2, 3, 4, 5], n=2)) == [
        1,
        2,
        None,
        3,
        4,
        None,
        5,
    ]
    assert list(mi.intersperse('x', [])) == []
    with pytest.raises(ValueError, match='n must be > 0'):
        list(mi.intersperse('x', [1], n=0))
    assert list(mi.padded([1, 2, 3], '?', 5)) == [1, 2, 3, '?', '?']
    assert list(mi.padded([1, 2, 3], n=2)) == [1, 2, 3]
    assert list(mi.padded([1, 2, 3, 4], n=3, next_multiple=True)) == [
        1,
        2,
        3,
        4,
        None,
        None,
    ]
    with pytest.raises(ValueError, match='n must be at least 1'):
        list(mi.padded([1], n=0))
    assert list(mi.repeat_each('ABC', 3)) == list('AAABBBCCC')
    assert list(mi.repeat_each('AB')) == ['A', 'A', 'B', 'B']
    assert list(mi.repeat_each('AB', 0)) == []
    last = mi.repeat_last(range(3))
    assert [next(last) for _ in range(5)] == [0, 1, 2, 2, 2]
    empty = mi.repeat_last([], default=42)
    assert [next(empty) for _ in range(2)] == [42, 42]
    cycled = mi.count_cycle('AB', 3)
    assert list(cycled) == [
        (0, 'A'),
        (0, 'B'),
        (1, 'A'),
        (1, 'B'),
        (2, 'A'),
        (2, 'B'),
    ]
    assert list(mi.count_cycle([], 3)) == []
    doubled = mi.iterate(lambda x: 2 * x, 1)
    assert [next(doubled) for _ in range(5)] == [1, 2, 4, 8, 16]
    assert list(mi.interleave([1, 2, 3], [4, 5], [6, 7, 8])) == [
        1,
        4,
        6,
        2,
        5,
        7,
    ]
    assert list(mi.interleave_longest([1, 2, 3], [4, 5], [6, 7, 8])) == [
        1,
        4,
        6,
        2,
        5,
        7,
        3,
        8,
    ]
    assert list(mi.interleave_evenly([[1, 2, 3, 4, 5], ['a', 'b']])) == [
        1,
        2,
        'a',
        3,
        4,
        'b',
        5,
    ]
    with pytest.raises(ValueError, match='could not be determined'):
        list(mi.interleave_evenly([iter([1, 2]), 'ab']))
    with pytest.raises(ValueError, match='Mismatching number'):
        list(mi.interleave_evenly(['ab', 'cd'], lengths=[2]))
    mixed = list(mi.interleave_randomly([1, 2, 3], 'ab'))
    assert sorted(map(str, mixed)) == ['1', '2', '3', 'a', 'b']
    assert [x for x in mixed if x in (1, 2, 3)] == [1, 2, 3]
    assert list(mi.collapse([(1, 2), ([3, 4], [[5], [6]])])) == [
        1,
        2,
        3,
        4,
        5,
        6,
    ]
    nested = [(1, 2), ([3, 4], [[5], [6]])]
    assert list(mi.collapse(nested, levels=1)) == [1, 2, [3, 4], [[5], [6]]]
    assert list(mi.collapse(['ab', ('cd', 'ef')])) == ['ab', 'cd', 'ef']
    kept = mi.collapse(['ab', ('cd', 'ef')], base_type=tuple)
    assert list(kept) == ['ab', ('cd', 'ef')]
    assert list(mi.value_chain(1, 2, 3, [4, 5, 6])) == [1, 2, 3, 4, 5, 6]
    assert list(mi.value_chain('12', '34', ['56', '78'])) == [
        '12',
        '34',
        '56',
        '78',
    ]
    assert list(mi.zip_broadcast('a', [1, 2, 3])) == [
        ('a', 1),
        ('a', 2),
        ('a', 3),
    ]
    assert list(mi.zip_broadcast(1, 2)) == [(1, 2)]
    assert list(mi.zip_broadcast('a', [1, 2], [3])) == [('a', 1, 3)]
    with pytest.raises(ValueError):
        list(mi.zip_broadcast('a', [1, 2], [3], strict=True))
    assert list(mi.takewhile_inclusive(lambda x: x < 5, [1, 4, 6, 4])) == [
        1,
        4,
        6,
    ]
    assert list(mi.takewhile_inclusive(lambda x: x < 5, [])) == []
    assert mi.join_mappings(score={'e': 50, 'c': 60}, time={'e': 30}) == {
        'e': {'score': 50, 'time': 30},
        'c': {'score': 60},
    }
    assert mi.join_mappings() == {}
