# R/pipeline.R

library(Luminescence)

# ============================================================
# Common: data loading
# ============================================================
# BIN/RDA/RData 파일을 읽고, 이후 분석 단계에서 공통으로 사용할
# Risoe.BINfileData 객체와 metadata 정보를 반환한다.

load_bin_data <- function(path) {
  # ------------------------------------------------------------
  # 1. path 입력 검증
  # ------------------------------------------------------------
  if (missing(path) || is.null(path) || length(path) != 1 || !nzchar(path)) {
    stop("파일 경로가 비어 있거나 올바르지 않습니다.")
  }

  path <- as.character(path)

  # ------------------------------------------------------------
  # 2. 파일 존재 여부 검증
  # ------------------------------------------------------------
  if (!file.exists(path)) {
    stop(paste0("파일을 찾을 수 없습니다: ", path))
  }

  # ------------------------------------------------------------
  # 3. 경로 정규화
  #    - Python/Streamlit/SQL/JSON 저장 시 경로 일관성 확보
  # ------------------------------------------------------------
  normalized_path <- normalizePath(
    path,
    winslash = "/",
    mustWork = TRUE
  )

  file_name <- basename(normalized_path)
  ext <- tolower(tools::file_ext(normalized_path))

  # ------------------------------------------------------------
  # 4. 확장자 검증
  # ------------------------------------------------------------
  supported_ext <- c("bin", "rda", "rdata")

  if (!(ext %in% supported_ext)) {
    stop(
      paste0(
        "지원하지 않는 파일 형식입니다: ",
        ext,
        " / 지원 형식: ",
        paste(supported_ext, collapse = ", ")
      )
    )
  }

  object_name <- NA_character_
  bin_data <- NULL

  # ------------------------------------------------------------
  # 5. BIN 파일 로딩
  # ------------------------------------------------------------
  if (ext == "bin") {
    bin_data <- read_BIN2R(
      file = normalized_path,
      verbose = FALSE
    )

    object_name <- "read_BIN2R_result"
  }

  # ------------------------------------------------------------
  # 6. RDA/RData 파일 로딩
  #    - 별도 environment에 load해서 현재 환경 오염 방지
  # ------------------------------------------------------------
  else if (ext %in% c("rda", "rdata")) {
    load_env <- new.env(parent = emptyenv())

    loaded_names <- load(
      file = normalized_path,
      envir = load_env
    )

    if (length(loaded_names) == 0) {
      stop("RDA/RData 파일 안에 로드된 객체가 없습니다.")
    }

    candidates <- loaded_names[
      sapply(loaded_names, function(name) {
        obj <- get(name, envir = load_env)
        inherits(obj, "Risoe.BINfileData")
      })
    ]

    if (length(candidates) == 0) {
      stop("RDA/RData 파일 안에서 Risoe.BINfileData 객체를 찾지 못했습니다.")
    }

    object_name <- candidates[1]
    bin_data <- get(object_name, envir = load_env)
  }

  # ------------------------------------------------------------
  # 7. 최종 객체 타입 검증
  # ------------------------------------------------------------
  if (!inherits(bin_data, "Risoe.BINfileData")) {
    stop("불러온 객체가 Risoe.BINfileData 형식이 아닙니다.")
  }

  # ------------------------------------------------------------
  # 8. METADATA 검증
  # ------------------------------------------------------------
  if (is.null(bin_data@METADATA)) {
    stop("Risoe.BINfileData 객체에 METADATA 슬롯이 없습니다.")
  }

  if (nrow(bin_data@METADATA) == 0) {
    stop("Risoe.BINfileData 객체의 METADATA가 비어 있습니다.")
  }

  metadata <- bin_data@METADATA
  metadata_columns <- colnames(metadata)

  # ------------------------------------------------------------
  # 9. POSITION 컬럼 검증
  # ------------------------------------------------------------
  if (!"POSITION" %in% metadata_columns) {
    stop("METADATA에서 POSITION 컬럼을 찾지 못했습니다.")
  }

  positions <- sort(unique(metadata$POSITION))
  positions <- positions[!is.na(positions)]

  if (length(positions) == 0) {
    stop("POSITION 정보를 찾지 못했습니다.")
  }

  # ------------------------------------------------------------
  # 10. 기본 record type 요약
  # ------------------------------------------------------------
  record_types <- character(0)

  if ("LTYPE" %in% metadata_columns) {
    record_types <- sort(unique(as.character(metadata$LTYPE)))
    record_types <- record_types[!is.na(record_types)]
  }

  # ------------------------------------------------------------
  # 11. 반환
  # ------------------------------------------------------------
  list(
    bin_data = bin_data,
    metadata = metadata,

    file_path = normalized_path,
    file_name = file_name,
    file_type = ext,

    object_name = object_name,

    n_metadata_rows = as.integer(nrow(metadata)),
    metadata_columns = as.character(metadata_columns),

    n_positions = as.integer(length(positions)),
    positions = as.integer(positions),

    record_types = as.character(record_types)
  )
}

# ============================================================
# Version1: upload & position inspect
# ============================================================
# load_bin_data()로 불러온 데이터에서 전체 POSITION 정보를 요약한다.
# Upload & Inspect 탭에서 파일 구조, metadata, POSITION 목록을 확인하는 데 사용한다.

inspect_positions <- function(path) {
  loaded <- load_bin_data(path)

  list(
    file = loaded$file_name,
    file_path = loaded$file_path,
    file_type = loaded$file_type,
    object_name = loaded$object_name,

    n_metadata_rows = loaded$n_metadata_rows,
    metadata_columns = loaded$metadata_columns,

    n_positions = loaded$n_positions,
    positions = loaded$positions,

    record_types = loaded$record_types
  )
}

# Version2: signal analysis
# ---------------------------
# Version1에서 구현한 파일 로딩/position 확인 흐름을 기반으로,
# 사용자가 선택한 POSITION의 RLum record 목록을 확인하고
# 선택한 record의 신호 곡선을 저장/확인하는 단계다.
#
#
# 3. inspect_rlum_records_by_position()
#    - 선택한 POSITION에 해당하는 metadata row와 RLum record 정보를 요약
#    - record_index, LTYPE, DTYPE, RUN, SET, IRR_TIME, NPOINTS 등을 반환
#
# 4. save_rlum_record_plot()
#    - 선택한 POSITION의 특정 record를 plot으로 저장
#    - 연구자가 신호 형태를 확인하고 signal/background integral을 정할 수 있게 함
# ---------------------------
inspect_rlum_records_by_position <- function(path, pos) {
  loaded <- load_bin_data(path)

  bin_data <- loaded$bin_data
  metadata <- loaded$metadata

  pos <- as.integer(pos)

  metadata_index <- which(metadata$POSITION == pos)
  meta_pos <- metadata[metadata_index, , drop = FALSE]

  if (nrow(meta_pos) == 0) {
    stop(paste0("해당 POSITION의 metadata를 찾지 못했습니다: ", pos))
  }

  obj <- Risoe.BINfileData2RLum.Analysis(
    object = bin_data,
    pos = pos
  )

  if (length(obj) == 0) {
    stop(paste0("해당 POSITION의 RLum record를 찾지 못했습니다: ", pos))
  }

  if (nrow(meta_pos) != length(obj)) {
    warning(
      paste0(
        "METADATA record 수(",
        nrow(meta_pos),
        ")와 RLum.Analysis record 수(",
        length(obj),
        ")가 다릅니다. 가능한 범위까지만 사용합니다."
      )
    )
  }

  n <- min(nrow(meta_pos), length(obj))

  meta_pos <- meta_pos[seq_len(n), , drop = FALSE]
  metadata_index <- metadata_index[seq_len(n)]

  record_index <- seq_len(n)

  get_col <- function(df, col, default = NA) {
    if (col %in% colnames(df)) {
      return(df[[col]])
    }

    rep(default, nrow(df))
  }

  record_type <- as.character(get_col(meta_pos, "LTYPE", "UNKNOWN"))
  dtype <- as.character(get_col(meta_pos, "DTYPE", "UNKNOWN"))
  comment <- as.character(get_col(meta_pos, "COMMENT", ""))
  run <- as.integer(get_col(meta_pos, "RUN", NA))
  set <- as.integer(get_col(meta_pos, "SET", NA))
  irr_time <- as.numeric(get_col(meta_pos, "IRR_TIME", NA))
  npoints <- as.integer(get_col(meta_pos, "NPOINTS", NA))
  low <- as.numeric(get_col(meta_pos, "LOW", NA))
  high <- as.numeric(get_col(meta_pos, "HIGH", NA))
  an_temp <- as.numeric(get_col(meta_pos, "AN_TEMP", NA))
  an_time <- as.numeric(get_col(meta_pos, "AN_TIME", NA))
  light_source <- as.character(get_col(meta_pos, "LIGHTSOURCE", ""))

  record_label <- paste0(
    "#", record_index,
    " | ", record_type,
    " | ", dtype,
    " | ", comment,
    " | RUN ", run,
    " | SET ", set,
    " | IRR ", irr_time
  )

  list(
    position = as.integer(pos),
    n_records = as.integer(n),
    record_index = as.integer(record_index),
    metadata_index = as.integer(metadata_index),
    record_type = as.character(record_type),
    dtype = as.character(dtype),
    comment = as.character(comment),
    run = as.integer(run),
    set = as.integer(set),
    irr_time = as.numeric(irr_time),
    npoints = as.integer(npoints),
    low = as.numeric(low),
    high = as.numeric(high),
    an_temp = as.numeric(an_temp),
    an_time = as.numeric(an_time),
    light_source = as.character(light_source),
    record_label = as.character(record_label)
  )
}

save_rlum_record_plot <- function(path, pos, record_index, output_dir) {
  loaded <- load_bin_data(path)
  bin_data <- loaded$bin_data

  pos <- as.integer(pos)
  record_index <- as.integer(record_index)

  obj <- Risoe.BINfileData2RLum.Analysis(
    object = bin_data,
    pos = pos
  )

  if (length(obj) == 0) {
    stop(paste0("해당 POSITION의 RLum record를 찾지 못했습니다: ", pos))
  }

  if (record_index < 1 || record_index > length(obj)) {
    stop(
      paste0(
        "존재하지 않는 record index입니다: ",
        record_index,
        " / 가능한 범위: 1:",
        length(obj)
      )
    )
  }

  if (!dir.exists(output_dir)) {
    dir.create(output_dir, recursive = TRUE)
  }

  output_dir <- normalizePath(
    output_dir,
    winslash = "/",
    mustWork = TRUE
  )

  file_name <- sprintf(
    "position_%03d_record_%03d_rlum.png",
    pos,
    record_index
  )

  file_path <- file.path(output_dir, file_name)

  png(filename = file_path, width = 1200, height = 800, res = 120)
  on.exit(dev.off(), add = TRUE)

  plot_RLum(obj[record_index])

  normalized_file_path <- normalizePath(
    file_path,
    winslash = "/",
    mustWork = TRUE
  )

  list(
    position = as.integer(pos),
    record_index = as.integer(record_index),
    plot_file = as.character(normalized_file_path)
  )
}