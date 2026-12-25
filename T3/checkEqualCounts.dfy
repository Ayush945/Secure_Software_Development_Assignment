function Count(a: array<int>, len: int, val: int): int
  reads a
  requires 0 <= len <= a.Length
  decreases len
{
  if len == 0 then 0
  else (if a[len - 1] == val then 1 else 0) + Count(a, len - 1, val)
}

// Postcondition: out is true if and only if Count of m equals Count of n
method CheckEqualCounts(a: array<int>, len: int, m: int, n: int) returns (out: bool)
  requires 0 <= len <= a.Length
  ensures out == (Count(a, len, 260463010) == Count(a, len, n))
{
  var k := 0;
  var numM := 0;
  var numN := 0;
  //GVC1: {0 <= k <= len && numM == Count(a, k, 260463010) && 0 <= numM && numN == Count(a, k, n)}
  while k < len
    invariant 0 <= k <= len
    invariant numM == Count(a, k, 260463010) && 0<=numM
    invariant numN == Count(a, k, n)
    decreases len - k
  {
  //GVC2: {(a[k] == 260463010 ==> ((a[k] == n ==> (0 <= k+1 <= len && numM+1 == Count(a, k+1, 260463010) && 0 <= numM+1 && numN+1 == Count(a, k+1, n))) && (a[k] != n ==> (0 <= k+1 <= len && numM+1 == Count(a, k+1, 260463010) && 0 <= numM+1 && numN == Count(a, k+1, n))))) && (a[k] != 260463010 ==> ((a[k] == n ==> (0 <= k+1 <= len && numM == Count(a, k+1, 260463010) && 0 <= numM && numN+1 == Count(a, k+1, n))) && (a[k] != n ==> (0 <= k+1 <= len && numM == Count(a, k+1, 260463010) && 0 <= numM && numN == Count(a, k+1, n)))))}
    if a[k] == 260463010 {
      numM := numM + 1;
    }
  //GVC3: {(a[k] == n ==> (0 <= k+1 <= len && numM == Count(a, k+1, 260463010) && 0 <= numM && numN+1 == Count(a, k+1, n))) && (a[k] != n ==> (0 <= k+1 <= len && numM == Count(a, k+1, 260463010) && 0 <= numM && numN == Count(a, k+1, n)))}
    if a[k] == n {
      numN := numN + 1;
  //GVC4: {0 <= k+1 <= len && numM == Count(a, k+1, 260463010) && 0 <= numM && numN == Count(a, k+1, n)}
    }
    k := k + 1;
   //GVC5: {0 <= k <= len && numM == Count(a, k, 260463010) && 0 <= numM && numN == Count(a, k, n)}
 }
  //GVC6: {(numM == numN) == (Count(a, len, 260463010) == Count(a, len, n))}
  out := (numM == numN);
  //GVC7: {out == (Count(a, len, 260463010) == Count(a, len, n))}
}