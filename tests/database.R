if(dir.exists(".library")) .libPaths(c(normalizePath(".library"),.libPaths()))
source("R/utils.R");source("R/database.R");source("R/worker.R")
db<-database();manifest<-source_manifest()
stopifnot(length(db)==6507L,sum(unlist(manifest$source_counts))==length(db))
strings<-unlist(db,use.names=FALSE)
stopifnot(!any(restricted_id(strings)),!any(grepl("kegg",names(unlist(db)),ignore.case=TRUE)))
stopifnot(!search_sets(source="KEGG")$ok,!get_sets(list("hsa00010"))$ok)
timed<-isolated_worker(function()Sys.sleep(5),list(),.1)
stopifnot(!timed$ok,timed$error$code=="computation_timeout",run_bounded_analysis("catalog_info",list())$ok)
cat("Full catalog exclusion audit and worker timeout/recovery passed.\n")

immune <- search_sets(source="ImmuneCellMetabolomics",limit=100L)
stopifnot(immune$ok, immune$total==583L)
ids <- list("IMMUNE_ST001283_AN002127_C180_UP", "IMMUNE_ST001283_AN002127_C180_DOWN")
sets <- get_sets(ids,identifier="name",max_members=500L)
stopifnot(sets$ok,length(sets$sets)==2L,
  all(c("glucose-6-phosphate","glutamine","cystine") %in% unlist(sets$sets[[1]]$members)),
  all(c("aspartic acid","myo-inositol") %in% unlist(sets$sets[[2]]$members)))
source("R/analysis.R")
detected <- as.list(unique(unlist(lapply(sets$sets,function(s)s$members))))
up <- analyze_ora(list("glucose-6-phosphate","glutamine","cystine"),detected,ids)
down <- analyze_ora(list("aspartic acid","myo-inositol"),detected,ids)
stopifnot(up$ok,down$ok,length(up$results)==2L,length(down$results)==2L)
up_counts <- setNames(vapply(up$results,function(r)r$overlap_count,integer(1)),vapply(up$results,function(r)r$set_id,character(1)))
down_counts <- setNames(vapply(down$results,function(r)r$overlap_count,integer(1)),vapply(down$results,function(r)r$set_id,character(1)))
stopifnot(up_counts[[ids[[1]]]]==3L,up_counts[[ids[[2]]]]==0L,
  down_counts[[ids[[1]]]]==0L,down_counts[[ids[[2]]]]==2L)
cat("Immune set retrieval and separate UP/DOWN ORA passed.\n")

alanine <- search_sets_by_metabolite(" Alanine ",limit=100L)
stopifnot(alanine$ok,alanine$total==52L,alanine$returned==52L,!alanine$truncated,
  !anyDuplicated(vapply(alanine$results,function(r)r$id,character(1))))
studies <- search_sets_by_metabolite("Alanine",studies_only=TRUE,limit=100L)
stopifnot(studies$ok,studies$total==35L)
page <- run_bounded_analysis("search_sets_by_metabolite",
  list(query="ALANINE",source="ImmuneCellMetabolomics",limit=2L,offset=5L))
stopifnot(page$ok,page$total==7L,page$returned==2L,!page$truncated,
  page$results[[1]]$study_id=="ST002322",page$results[[1]]$matches[[1]]$direction=="up",
  page$results[[2]]$study_id=="MTBLS1140",page$results[[2]]$matches[[1]]$direction=="down",
  length(page$results[[2]]$study_urls)==1L,is.null(page$results[[2]]$matches[[1]]$fdr))
stopifnot(search_sets_by_metabolite("HMDB0000161",source="WikiPathways")$total==14L,
  search_sets_by_metabolite("Alanine",source="ImmuneCellMetabolomics",offset=7L)$returned==0L,
  !search_sets_by_metabolite("C00031")$ok,!search_sets_by_metabolite("Alanine",source="KEGG")$ok)
cat("Metabolite membership search, study metadata, pagination and worker dispatch passed.\n")

integmet <- search_sets_by_metabolite("CHEBI:16977",source="integMET")
stopifnot(integmet$ok,integmet$total==39L,
  all(vapply(integmet$results[1:12],function(r)length(r$study_urls)>0L,logical(1))),
  any(vapply(integmet$results,function(r)is.numeric(r$matches[[1]]$reported_ratio),logical(1))))

new_id <- "ST000003_AN000003_00000002"
new_key <- "IOYKZPNDXIIXLN-LOQSCQKMSA-N"
new_profile <- get_sets(list(new_id),identifier="inchikey")
stopifnot(new_profile$ok,new_profile$sets[[1]]$member_count==10L,
  new_key %in% unlist(new_profile$sets[[1]]$members))
new_matches <- search_sets_by_metabolite(new_key,source="integMET",limit=100L)
new_match <- Filter(function(r)identical(r$id,new_id),new_matches$results)[[1]]
stopifnot(new_match$study_id=="ST000003",new_match$matches[[1]]$direction=="down",
  isTRUE(all.equal(new_match$matches[[1]]$reported_ratio,0.1140558317246287)),
  "https://identifiers.org/metabolomicsworkbench:ST000003" %in% unlist(new_match$study_urls),
  !any(grepl("metabolights/ST",unlist(new_match$study_urls),fixed=TRUE)))
