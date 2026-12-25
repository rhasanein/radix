; The roles are marked on the words, so their order doesn't matter.
(define (hit :agent :patient)
  (+ agent " hit " patient))

(print (hit :agent "Salma" :patient "Musa"))
(print (hit :patient "Musa" :agent "Salma"))
