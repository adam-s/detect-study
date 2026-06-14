const chunk = <T>(items: T[], n: number): T[][] =>
  Array.from({ length: Math.ceil(items.length / n) }, (_, i) =>
    items.filter((_, j) => Math.floor(j / n) === i),
  );

console.log(JSON.stringify(chunk([1, 2, 3, 4, 5], 2)));
console.log(JSON.stringify(chunk(["a", "b", "c", "d", "e", "f", "g"], 3)));
