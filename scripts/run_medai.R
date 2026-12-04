# MedAI Live: random-effects meta-analyses (REML, metafor) on log risk ratios.
# Input  data/meta_input.csv (built by scripts/build_data.py)
# Output results/forest_data.json
suppressPackageStartupMessages({ library(metafor); library(jsonlite) })
args <- commandArgs(trailingOnly = FALSE)
root <- normalizePath(file.path(dirname(sub("--file=", "", args[grep("--file=", args)])), ".."))
d <- read.csv(file.path(root, "data", "meta_input.csv"), stringsAsFactors = FALSE, encoding = "UTF-8")

LAB <- list(DET = "Detection / new diagnosis (cancer, precancer and other conditions)",
            SMOK = "Smoking abstinence (chatbot-supported cessation)")

fit <- function(x) {
  if (nrow(x) < 2) return(NULL)
  m <- rma(yi, vi, data = x, method = "REML")
  pr <- predict(m)
  list(k = nrow(x), est = exp(m$b[1]), lo = exp(m$ci.lb), hi = exp(m$ci.ub),
       pi_lo = exp(pr$pi.lb), pi_hi = exp(pr$pi.ub), p = m$pval, i2 = m$I2, tau2 = m$tau2)
}
sub_test <- function(x, fac) {
  lv <- table(x[[fac]]); lv <- names(lv[lv >= 2])
  x <- x[x[[fac]] %in% lv, ]
  if (length(lv) < 2) return(NULL)
  m <- rma(yi, vi, mods = ~ factor(x[[fac]]), data = x, method = "REML")
  list(p_interaction = m$QMp,
       levels = lapply(lv, function(l) c(list(level = l), fit(x[x[[fac]] == l, ]))))
}

out <- list()
for (cmp in unique(d$comparison)) for (ep in unique(d$ep[d$comparison == cmp])) {
  x <- d[d$comparison == cmp & d$ep == ep, ]
  if (nrow(x) < 1) next
  st <- lapply(seq_len(nrow(x)), function(i) list(id = x$id[i], label = x$label[i], domain = x$domain[i],
        population = x$population[i], n = x$n[i], est = exp(x$yi[i]),
        lo = exp(x$yi[i] - 1.96 * sqrt(x$vi[i])), hi = exp(x$yi[i] + 1.96 * sqrt(x$vi[i])),
        weight = 100 * (1 / x$vi[i]) / sum(1 / x$vi)))
  bd <- list(); for (dm in unique(x$domain)) { f <- fit(x[x$domain == dm, ]); bd[[dm]] <- if (is.null(f)) list(k = sum(x$domain == dm)) else f }
  bv <- list(cancer = fit(x[x$population == "Cancer or precancer", ]), beyond = fit(x[x$population != "Cancer or precancer", ]))
  sg <- list(Population = sub_test(x, "population"), Stage = sub_test(x, "domain"))
  sg <- sg[!sapply(sg, is.null)]
  out[[cmp]][[ep]] <- list(measure = "RR", label = LAB[[ep]], favours_low = FALSE, pooled = fit(x),
                           by_domain = bd, by_view = bv[!sapply(bv, is.null)], subgroups = sg, studies = st)
}
write(toJSON(out, auto_unbox = TRUE, digits = 6, null = "null"), file.path(root, "results", "forest_data.json"))
for (cmp in names(out)) for (ep in names(out[[cmp]])) { p <- out[[cmp]][[ep]]$pooled
  if (!is.null(p)) cat(sprintf("%s %s: RR %.2f [%.2f-%.2f], k=%d, I2=%.0f%%\n", cmp, ep, p$est, p$lo, p$hi, p$k, p$i2)) }
for (v in c("cancer", "beyond")) { p <- out$assist$DET$by_view[[v]]; if (!is.null(p)) cat(sprintf("DET %s: RR %.2f [%.2f-%.2f], k=%d\n", v, p$est, p$lo, p$hi, p$k)) }
