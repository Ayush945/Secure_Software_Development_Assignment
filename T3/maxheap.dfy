// You need to add the definition of IsMaxHeap and any other predicates/functions and methods used in your code.
const ID: nat := 260463010

function Parent(i: int): int { (i - 1) / 2 }

predicate IsComplete(k: nat)
{
  forall i :: 0 < i < k ==> 0 <= Parent(i) < i
}

predicate HeapFrom(a: array<nat>, k: nat, start: nat)
  requires k <= a.Length
  reads a
{
  forall c {:trigger a[c]} :: 0 < c < k && start <= (c - 1) / 2 ==> a[(c - 1) / 2] >= a[c]
}

predicate AllBelowID(a: array<nat>)
  reads a
{
  forall i :: 0 <= i < a.Length ==> a[i] < ID
}


predicate IsMaxHeap(a: array<nat>, k: nat)
  reads a
{
  k <= a.Length && IsComplete(k) && HeapFrom(a, k, 0) &&
  forall i :: 0 <= i < k ==> a[i] < ID
}

method SiftDown(a: array<nat>, start: nat)
  requires start < a.Length
  requires HeapFrom(a, a.Length, start + 1)
  requires AllBelowID(a)
  modifies a
  ensures HeapFrom(a, a.Length, start)
  ensures AllBelowID(a)
  ensures multiset(a[..]) == multiset(old(a[..]))
{
  var i := start;
  while 2 * i + 1 < a.Length
    invariant start <= i < a.Length
    invariant forall c {:trigger a[c]} :: 0 < c < a.Length && start <= (c - 1) / 2 && (c - 1) / 2 != i ==> a[(c - 1) / 2] >= a[c]
    invariant forall c {:trigger a[c]} :: 0 < c < a.Length && (c - 1) / 2 == i && i > start ==> a[(i - 1) / 2] >= a[c]
    invariant AllBelowID(a)
    invariant multiset(a[..]) == multiset(old(a[..]))
    decreases a.Length - i
  {
    var child := 2 * i + 1;
    if child + 1 < a.Length && a[child + 1] > a[child] {
      child := child + 1;
    }
    if a[i] >= a[child] {
      return;
    }
    a[i], a[child] := a[child], a[i];
    i := child;
  }
}

// Bottom-up Max-Heap construction (Floyd's Algorithm)
method BuildMaxHeap(a: array<nat>)
  //add any required precodition
  requires forall i :: 0 <= i < a.Length ==> a[i] < ID
  modifies a
  ensures IsMaxHeap(a, a.Length) // IMPORTANT: Do NOT remove this postcondition
  ensures multiset(a[..]) == multiset(old(a[..]))
  {
    // Add your code here 
    var i := a.Length / 2;
  while i > 0
    invariant 0 <= i <= a.Length / 2
    invariant HeapFrom(a, a.Length, i)
    invariant AllBelowID(a)
    invariant multiset(a[..]) == multiset(old(a[..]))
  {
    i := i - 1;
    SiftDown(a, i);
  }
}

// The elements of s that are smaller than ID, in their original order
function Below(s: seq<nat>): seq<nat>
  ensures forall i :: 0 <= i < |Below(s)| ==> Below(s)[i] < ID
{
  if |s| == 0 then []
  else Below(s[..|s| - 1]) + (if s[|s| - 1] < ID then [s[|s| - 1]] else [])
}

// Filters out the elements that are not smaller than ID, then builds the max-heap
method BuildFilteredMaxHeap(a: array<nat>) returns (b: array<nat>)
  ensures fresh(b)
  ensures IsMaxHeap(b, b.Length)
  ensures multiset(b[..]) == multiset(Below(a[..]))
{
  var kept: seq<nat> := [];
  for i := 0 to a.Length
    invariant kept == Below(a[..i])
  {
    assert a[..i + 1][..i] == a[..i];
    if a[i] < ID {
      kept := kept + [a[i]];
    }
  }
  assert a[..a.Length] == a[..];
  b := new nat[|kept|](j requires 0 <= j < |kept| => kept[j]);
  assert b[..] == kept;
  BuildMaxHeap(b);
  
}