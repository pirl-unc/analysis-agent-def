# compact(path): a script's code by line number, comments removed and long string literals shortened,
# so a stage-3 reading can be checked against the script quickly. Sourced by review.R and lines.R.
# compact(path): named character vector, line number -> code with comments removed and long strings shortened
compact <- function(path, maxstr = 50) {
  pd <- getParseData(parse(path, keep.source = TRUE))
  pd <- pd[pd$terminal & pd$token != "COMMENT", ]
  pd <- pd[order(pd$line1, pd$col1), ]
  txt <- ifelse(pd$token == "STR_CONST" & nchar(pd$text) > maxstr,
                paste0(substr(pd$text, 1, maxstr - 8), "…", substr(pd$text, nchar(pd$text) - 3, nchar(pd$text))), pd$text)
  txt <- gsub("\n", "\\\\n", txt)
  out <- tapply(seq_len(nrow(pd)), pd$line1, function(ix) {
    s <- ""; prev <- NA
    for (i in ix) { sep <- if (is.na(prev) || pd$col1[i] == prev + 1) "" else " "; s <- paste0(s, sep, txt[i]); prev <- pd$col2[i] }
    s })
  setNames(as.character(out), names(out))
}
