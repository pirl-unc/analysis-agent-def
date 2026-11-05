# What a fingerprint must do: be the same for the same object in two sessions, and differ
# for every change an undeclared operation could make. The four cases the architecture
# review named for the transformation audit are here as tests: sign reversal, row-ID
# permutation, a changed axis, and a changed value (REV-02).

df <- function(n = 5) data.frame(id = paste0("r", seq_len(n)), a = seq_len(n) * 1.5,
                                 b = rev(seq_len(n)), stringsAsFactors = FALSE)

test_that("the same object fingerprints identically", {
  expect_identical(fingerprint(df()), fingerprint(df()))
})

test_that("the RNG state of the caller is not perturbed", {
  set.seed(1); before <- .Random.seed
  fingerprint(matrix(seq_len(1000 * 3), nrow = 1000))
  expect_identical(.Random.seed, before)
})

test_that("a sampled fingerprint is stable across calls when the object is larger than the cap", {
  m <- matrix(seq_len(500 * 300), nrow = 500,
              dimnames = list(paste0("r", seq_len(500)), paste0("c", seq_len(300))))
  expect_identical(fingerprint(m), fingerprint(m))
  expect_identical(fingerprint(m)$dims, c(500L, 300L))
})

test_that("a sign reversal changes the fingerprint", {
  a <- df(); b <- df(); b$a <- -b$a
  expect_false(identical(fingerprint(a), fingerprint(b)))
})

test_that("permuting the rows changes the fingerprint", {
  a <- df(); b <- a[rev(seq_len(nrow(a))), ]
  rownames(b) <- NULL
  expect_false(identical(fingerprint(a), fingerprint(b)))
})

test_that("changing one value changes the fingerprint", {
  a <- df(); b <- df(); b$b[2] <- b$b[2] + 1L
  expect_false(identical(fingerprint(a), fingerprint(b)))
})

test_that("adding a column changes the fingerprint", {
  a <- df(); b <- df(); b$extra <- "x"
  expect_false(identical(fingerprint(a), fingerprint(b)))
  expect_false(identical(fingerprint(a)$dims, fingerprint(b)$dims))
})

test_that("renaming a column changes the fingerprint even when the values do not", {
  a <- df(); b <- df(); names(b)[2] <- "A"
  expect_identical(fingerprint(a)$dims, fingerprint(b)$dims)
  expect_false(identical(fingerprint(a)$dimnames_hash, fingerprint(b)$dimnames_hash))
})

test_that("a matrix transposed along the other axis does not pass as the same object", {
  m <- matrix(seq_len(12), nrow = 3)
  expect_false(identical(fingerprint(m), fingerprint(t(m))))
})

test_that("a list fingerprints by its elements and their names", {
  a <- list(x = df(), y = 1:3)
  b <- list(x = df(), y = 1:3)
  expect_identical(fingerprint(a), fingerprint(b))
  names(b) <- c("x", "z")
  expect_false(identical(fingerprint(a), fingerprint(b)))
})

test_that("a vector fingerprints by length, names and values", {
  expect_identical(fingerprint(c(a = 1, b = 2)), fingerprint(c(a = 1, b = 2)))
  expect_false(identical(fingerprint(c(a = 1, b = 2)), fingerprint(c(a = 1, b = 3))))
  expect_false(identical(fingerprint(c(a = 1, b = 2)), fingerprint(c(a = 1, z = 2))))
})

test_that("an unsupported object is refused rather than fingerprinted loosely", {
  expect_error(fingerprint(function(x) x), "unsupported object class")
})

test_that("check_fingerprint passes a matching object and writes nothing on a mismatch", {
  a <- df()
  expect_silent(check_fingerprint(a, fingerprint(a), "write_artifact(A001)", "step 1 (filter)"))
  b <- df(6)
  expect_error(check_fingerprint(b, fingerprint(a), "write_artifact(A001)", "step 1 (filter)"),
               "does not match the last declared step")
})

test_that("a NULL expectation checks nothing, so a manifest without fingerprints still writes", {
  expect_silent(check_fingerprint(df(), NULL, "write_artifact(A001)", "step 1"))
})

test_that("the message names the rows added and the step they were added after", {
  a <- df(5); b <- df(8)
  msg <- fingerprint_message("write_artifact(A001)", "step 3 (join)", fingerprint(a), fingerprint(b))
  expect_match(msg, "3 rows were added")
  expect_match(msg, "step 3 \\(join\\)")
  expect_match(msg, "no step declares it")
})

test_that("the message distinguishes a name change from a value change", {
  a <- df(); nm <- df(); names(nm)[2] <- "A"
  expect_match(fingerprint_message("x", "step 1", fingerprint(a), fingerprint(nm)),
               "names .* differ")
  v <- df(); v$a[1] <- 99
  expect_match(fingerprint_message("x", "step 1", fingerprint(a), fingerprint(v)),
               "sampled values differ")
})
