#!/usr/bin/env python3
"""Whether two VCF-style alleles at nearby positions make the same sequence, for a verification
script that checks an artifact's "catalogued variant carries the reported allele" label.

    from variant_alleles import same_haplotype
    same_haplotype(fetch, "1", 1000, "A", "AGCG", 1000, "AGCG", "AGCGGCG")   # True in a GCG repeat

`fetch(chrom, start, end)` returns the reference bases of the 1-based closed interval
[start, end] (pysam.FastaFile(...).fetch(chrom, start - 1, end) does). An allele is applied to
the reference by replacing REF at its position with ALT; two alleles are the same when they
give the same sequence over a window that covers both REF spans plus `flank` bases each side.
A left-aligned and a right-aligned call of one indel in a repeat are therefore the same, and
a reported insertion whose ALT string equals a catalogued deletion's REF string is not.
"""


def apply_allele(ref_seq, win_start, pos, ref, alt):
    """The window `ref_seq` (starting at 1-based `win_start`) with REF at `pos` replaced by ALT."""
    i = pos - win_start
    if i < 0 or ref_seq[i:i + len(ref)].upper() != ref.upper():
        raise ValueError(f"REF {ref} does not match the reference at {pos}")
    return ref_seq[:i] + alt + ref_seq[i + len(ref):]


def same_haplotype(fetch, chrom, pos1, ref1, alt1, pos2, ref2, alt2, flank=50):
    """True when ALT1 at pos1 and ALT2 at pos2 make the same sequence over the shared window."""
    if not all((ref1, alt1, ref2, alt2)) or any(c in a for a in (alt1, alt2) for c in "<>*[]."):
        raise ValueError("symbolic or empty allele")
    start = max(1, min(pos1, pos2) - flank)
    end = max(pos1 + len(ref1), pos2 + len(ref2)) + flank
    seq = fetch(chrom, start, end)
    return apply_allele(seq, start, pos1, ref1, alt1).upper() == apply_allele(seq, start, pos2, ref2, alt2).upper()


def catalogued_carries(fetch, vcf, chrom, pos, ref, alt, ids=None, reach=200):
    """True when a catalogued record overlapping `pos` (a pysam.VariantFile `vcf`, restricted to `ids`
    when given) has an alternate that makes the same sequence as ALT at `pos`. A record whose REF the
    reference does not hold is skipped and reported in the second element of the returned pair."""
    refused = []
    for v in vcf.fetch(chrom, max(0, pos - 1 - reach), pos + reach):
        if (ids is not None and v.id not in ids) or not (v.start < pos <= v.stop):
            continue
        for va in v.alts or ():
            try:
                if same_haplotype(fetch, chrom, pos, ref, alt, v.pos, v.ref, va):
                    return True, refused
            except ValueError as e:
                refused.append(f"{v.id}: {e}")
    return False, refused
