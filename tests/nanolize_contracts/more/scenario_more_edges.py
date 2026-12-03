import more_itertools as mi


def scenario_one_with_three_items():
    return mi.one([1, 2, 3])


def scenario_only_with_two_strings():
    return mi.only(['x', 'y'])


def scenario_first_of_empty_list():
    return mi.first([])


def scenario_numeric_range_float_step_repr_and_items():
    r = mi.numeric_range(0, 1, 0.25)
    return [repr(r), list(r), len(r), repr(r[1:3]), repr(r[::-1])]


def scenario_numeric_range_index_of_missing_value():
    return mi.numeric_range(0, 10, 2).index(3)


def scenario_peekable_prepend_then_negative_index():
    p = mi.peekable(iter(range(4)))
    p.prepend('x', 'y')
    return [p[-1], p[0], next(p), p[1:3], list(p)]


def scenario_seekable_seek_back_twice():
    it = mi.seekable(iter('abcd'))
    out = [next(it), next(it)]
    it.seek(1)
    out.append(list(it))
    it.seek(1)
    out.append(list(it))
    out.append(list(it.elements()))
    return out


def scenario_islice_extended_negative_step_with_bounds():
    return list(mi.islice_extended(iter(range(10)), -1, -8, -3))


def scenario_chunked_even_ten_items_by_four():
    return list(mi.chunked_even(range(10), 4))


def scenario_divide_four_parts_of_ten():
    return [list(part) for part in mi.divide(4, range(10))]


def scenario_interleave_evenly_three_lengths():
    return list(mi.interleave_evenly(['abcdef', [1, 2], 'XYZ']))


def scenario_set_partitions_four_items_two_groups():
    return list(mi.set_partitions('abcd', 2))


def scenario_distinct_permutations_mixed_types():
    return list(mi.distinct_permutations(['a', 1, 'a']))


def scenario_gray_product_three_by_two():
    return list(mi.gray_product(range(3), 'ab'))


def scenario_windowed_step_larger_than_window():
    return list(mi.windowed(range(7), 2, step=3))


def scenario_split_into_with_none_in_the_middle():
    return list(mi.split_into(range(8), [2, None, 3]))


def scenario_bucket_same_key_requested_twice():
    b = mi.bucket(iter('aAbBaA'), key=str.lower)
    first = b['a']
    second = b['a']
    return [next(first), next(second), list(first), list(second)]


def scenario_sequence_view_of_string_slice_and_repr():
    view = mi.SequenceView('hello')
    return [repr(view), view[1:4], len(view), view.count('l')]


def scenario_strictly_n_default_too_long():
    return list(mi.strictly_n('abcd', 2))


def scenario_extract_index_beyond_iterable():
    return list(mi.extract('abc', [1, 7]))


def scenario_nth_prime_first_ten():
    return [mi.nth_prime(n) for n in range(10)]


def scenario_minmax_with_key_and_ties():
    return mi.minmax(['bb', 'a', 'cc', 'd'], key=len)


def scenario_sort_together_two_keys_reverse():
    rows = [(1, 2, 1, 2), ('b', 'a', 'a', 'b'), (10, 20, 30, 40)]
    return mi.sort_together(rows, key_list=(0, 1), reverse=True)
