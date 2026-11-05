test_that("the version record names the package and a version", {
  v <- agentanalysis_version()
  expect_identical(v$name, "agentanalysis")
  expect_match(v$version, "^[0-9]+\\.[0-9]+\\.[0-9]+$")
})
