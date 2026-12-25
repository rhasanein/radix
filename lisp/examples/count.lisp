; A function can call itself, and give back another function.
(define (factorial n)
  (if (< n 2) 1 (* n (factorial (- n 1)))))

(define (add n) (fn (m) (+ n m)))

(let ((six (factorial 3)))
  (print six ((add 1) six)))
