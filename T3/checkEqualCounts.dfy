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
  ensures out == (Count(a, len, m) == Count(a, len, n))
{
  var k := 0;
  var numM := 0;
  var numN := 0;
  //GVC1: {}
  while k < len
    invariant 0 <= k <= len
    invariant numM == Count(a, k, m) && 0<=numM
    invariant numN == Count(a, k, n)
    decreases len - k
  {
  //GVC2: {}
    if a[k] == m {
      numM := numM + 1;
    }
  //GVC3: {}
    if a[k] == n {
      numN := numN + 1;
  //GVC4: {}
    }
    k := k + 1;
   //GVC5: {}
 }
  //GVC6: {}
  out := (numM == numN);
  //GVC7: {}
}