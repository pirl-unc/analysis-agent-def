# Rscript lines.R <script> <from-to> [width]: print a script's compact code over a line range.
source(file.path(dirname(normalizePath(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)))), "compact.R")); a <- commandArgs(TRUE); cc <- compact(a[1]); r <- as.integer(strsplit(a[2], "-")[[1]])
for (l in intersect(names(cc), as.character(r[1]:r[2]))) cat(sprintf("%4s| %s\n", l, substr(cc[[l]], 1, as.integer(if (length(a) > 2) a[3] else 240))))
