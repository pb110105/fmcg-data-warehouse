data_dir <- "data/raw/complete_journey"

read_source <- function(filename) {
  path <- file.path(data_dir, filename)

  if (!file.exists(path)) {
    stop("Không tìm thấy file: ", path,
         "\nHãy chạy từ thư mục gốc fmcg-data-warehouse.")
  }

  if (grepl("\\.rds$", filename, ignore.case = TRUE)) {
    return(readRDS(path))
  }

  env <- new.env()
  object_names <- load(path, envir = env)

  if (length(object_names) != 1L) {
    stop("File ", filename, " chứa nhiều đối tượng: ",
         paste(object_names, collapse = ", "))
  }

  env[[object_names[1]]]
}

products <- read_source("products.rda")
demographics <- read_source("demographics.rda")
campaigns <- read_source("campaigns.rda")
campaign_descriptions <- read_source("campaign_descriptions.rda")
coupons <- read_source("coupons.rda")
coupon_redemptions <- read_source("coupon_redemptions.rda")
transactions <- read_source("transactions.rds")

load_promotions <- FALSE

tables <- list(
  products = products,
  demographics = demographics,
  campaigns = campaigns,
  campaign_descriptions = campaign_descriptions,
  coupons = coupons,
  coupon_redemptions = coupon_redemptions,
  transactions = transactions
)

if (load_promotions) {
  promotions <- read_source("promotions.rds")
  tables[["promotions"]] <- promotions
}

overview <- data.frame(
  table_name = names(tables),
  rows = vapply(tables, nrow, integer(1)),
  columns = vapply(tables, ncol, integer(1)),
  row.names = NULL
)

print(overview)

column_details <- do.call(
  rbind,
  lapply(names(tables), function(table_name) {
    tbl <- tables[[table_name]]

    data.frame(
      table_name = table_name,
      column_name = names(tbl),
      data_type = vapply(
        tbl, function(x) paste(class(x), collapse = "/"), character(1)
      ),
      missing_values = vapply(
        tbl, function(x) sum(is.na(x)), numeric(1)
      ),
      row.names = NULL
    )
  })
)

print(column_details, row.names = FALSE)

show_table <- function(table_name, n = 200L) {
  if (!table_name %in% names(tables)) {
    stop("Bảng chưa được nạp: ", table_name)
  }

  if (!interactive()) {
    stop("Hãy gọi show_table() trong Terminal R của VS Code.")
  }

  tbl <- tables[[table_name]]

  if (is.infinite(n)) {
    View(tbl, title = table_name)
  } else {
    View(head(tbl, n), title = paste(table_name, "-", n, "dong dau"))
  }
}

if (interactive()) {
  View(overview)
}
