# Rscript span.R <script> <regex>: the line span of every top-level call whose text matches regex
# (for example write_artifact|write_figure), to cite as an operation's range.
a <- commandArgs(TRUE); ex <- parse(a[1], keep.source = TRUE); sr <- attr(ex, "srcref")
for (i in seq_along(ex)) { t <- paste(as.character(sr[[i]]), collapse = "\n"); if (grepl(a[2], t, perl = TRUE)) cat(sprintf("%d-%d  %s\n", sr[[i]][1], sr[[i]][3], substr(gsub("\\s+", " ", t), 1, 90))) }
