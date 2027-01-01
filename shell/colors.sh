# Shared Bash and Zsh colors, loaded before completion.
c_dir="1;38;2;121;207;255"      # bold sky — directories
c_exec="1;38;2;98;243;206"       # bold mint — executables
c_link="1;38;2;156;207;216"      # bold foam — symlinks
c_image="38;2;196;167;231"      # iris — images
c_video="38;2;235;188;186"      # rose — video
c_audio="38;2;246;193;119"      # gold — audio
c_doc="38;2;235;111;146"      # love — documents
c_archive="1;38;2;196;167;231"      # bold iris — archives
c_code="38;2;156;207;216"      # foam — source code
c_config="38;2;156;207;216"      # foam — config/data
c_lock="38;2;110;106;134"      # muted — lockfiles
c_build="38;2;196;167;231"      # iris — build artifacts

_ls_colors="di=${c_dir}:ex=${c_exec}:ln=${c_link}"
_ls_colors+=":*.jpg=${c_image}:*.jpeg=${c_image}:*.png=${c_image}:*.gif=${c_image}:*.bmp=${c_image}:*.svg=${c_image}:*.webp=${c_image}:*.ico=${c_image}:*.tiff=${c_image}"
_ls_colors+=":*.mp4=${c_video}:*.mkv=${c_video}:*.avi=${c_video}:*.mov=${c_video}:*.webm=${c_video}:*.flv=${c_video}:*.wmv=${c_video}"
_ls_colors+=":*.mp3=${c_audio}:*.flac=${c_audio}:*.wav=${c_audio}:*.ogg=${c_audio}:*.m4a=${c_audio}:*.aac=${c_audio}:*.opus=${c_audio}"
_ls_colors+=":*.pdf=${c_doc}:*.doc=${c_doc}:*.docx=${c_doc}:*.odt=${c_doc}:*.ppt=${c_doc}:*.pptx=${c_doc}:*.xls=${c_doc}:*.xlsx=${c_doc}:*.epub=${c_doc}:*.txt=${c_doc}:*.md=${c_doc}"
_ls_colors+=":*.tar=${c_archive}:*.gz=${c_archive}:*.zip=${c_archive}:*.7z=${c_archive}:*.rar=${c_archive}:*.bz2=${c_archive}:*.xz=${c_archive}:*.zst=${c_archive}:*.tgz=${c_archive}"
_ls_colors+=":*.py=${c_code}:*.js=${c_code}:*.ts=${c_code}:*.jsx=${c_code}:*.tsx=${c_code}:*.c=${c_code}:*.h=${c_code}:*.cpp=${c_code}:*.hpp=${c_code}:*.rs=${c_code}:*.go=${c_code}:*.java=${c_code}:*.rb=${c_code}:*.php=${c_code}:*.lua=${c_code}:*.sh=${c_code}:*.zsh=${c_code}:*.sql=${c_code}:*.html=${c_code}:*.css=${c_code}:*.scss=${c_code}"
_ls_colors+=":*.json=${c_config}:*.yaml=${c_config}:*.yml=${c_config}:*.toml=${c_config}:*.ini=${c_config}:*.conf=${c_config}:*.xml=${c_config}:*.csv=${c_config}:*.env=${c_config}:Dockerfile=${c_config}:Containerfile=${c_config}"
_ls_colors+=":*.lock=${c_lock}:package-lock.json=${c_lock}:yarn.lock=${c_lock}:Cargo.lock=${c_lock}"
_ls_colors+=":*.o=${c_build}:*.so=${c_build}:*.dylib=${c_build}:*.dll=${c_build}:*.exe=${c_build}:*.out=${c_build}:*.class=${c_build}"
export LS_COLORS="$_ls_colors"
unset _ls_colors

# Eza (modern ls) colors configuration (Rosé Pine)
export EZA_COLORS="da=38;2;110;106;134:ur=38;2;235;111;146:uw=38;2;246;193;119:ux=1;38;2;98;243;206:ue=1;38;2;98;243;206:gr=38;2;196;167;231:gw=38;2;246;193;119:gx=38;2;98;243;206:tr=38;2;196;167;231:tw=38;2;246;193;119:tx=38;2;98;243;206:sn=38;2;156;207;216:sb=38;2;196;167;231:df=38;2;196;167;231:ds=1;38;2;196;167;231"

# Bat syntax highlighter theme & Pager (Rosé Pine)
export BAT_THEME="rose-pine"
export BAT_PAGER="less -RF"

# Colored man pages via less termcap — Rosé Pine palette
export LESS_TERMCAP_mb=$'\e[1;38;2;235;111;146m'        # begin blinking    → love
export LESS_TERMCAP_md=$'\e[1;38;2;156;207;216m'        # begin bold        → foam
export LESS_TERMCAP_me=$'\e[0m'                         # end mode
export LESS_TERMCAP_se=$'\e[0m'                         # end standout-mode
export LESS_TERMCAP_so=$'\e[38;2;25;23;36;48;2;196;167;231m' # standout bar   → iris bg
export LESS_TERMCAP_ue=$'\e[0m'                         # end underline
export LESS_TERMCAP_us=$'\e[4;38;2;235;188;186m'        # underline         → rose

# Keep the list and preview transparent. Give the current row a solid violet bar.
yoru_fzf_colors="bg:-1,bg+:#514071,preview-bg:-1,gutter:-1,fg:#e0def4,fg+:#ffffff:bold"
yoru_fzf_colors+=",hl:#f6c177,hl+:#ffda88:bold,info:#9ccfd8,prompt:#62f3ce,pointer:#62f3ce"
yoru_fzf_colors+=",marker:#62f3ce:bold,spinner:#ebbcba,header:#c4a7e7,border:#908caa,query:#e0def4"
# Older fzf versions reject selected-* colors. Keep their check mark.
_yoru_marked="selected-bg:#214740,selected-fg:#b2ffeb:bold,selected-hl:#ffda88:bold"
if FZF_DEFAULT_OPTS= FZF_DEFAULT_OPTS_FILE= command fzf --color="$_yoru_marked" --version </dev/null >/dev/null 2>&1; then
    yoru_fzf_colors+=",$_yoru_marked"
fi
unset _yoru_marked

export FZF_DEFAULT_OPTS="\
  --height 50% --layout=reverse --border=rounded \
  --margin=1,4% --padding=1,2 \
  --prompt='   ' --highlight-line --pointer='❯' --gutter=' ' --marker='✓ ' \
  --color=$yoru_fzf_colors"

# Keep fzf's native Bash and Zsh history widgets in charge of insertion.
export FZF_CTRL_R_OPTS="\
  --min-height=16 --margin=1,2 --padding=0,1 \
  --border-label='  Y O R U   /   History  ' --border-label-pos=3 \
  --prompt='❯  ' --info=inline-right \
  --separator='─' --wrap --no-hscroll \
  --footer='↑↓  Ctrl+R Sort  Enter Insert  Esc Cancel' \
  --color=label:#62f3ce,footer:#9ccfd8,info:#acaac4,separator:#645e80"

# Keep icons in the display field only. Both shortcuts return plain paths.
yoru_files_command='python3 -I "$HOME/.local/lib/yoru/file_picker.py" list'
yoru_files_opts="\
  --ansi --delimiter='\\t' --accept-nth=2 --nth=2 --scheme=path \
  --height=90% --min-height=16 --margin=1,2 --padding=0,1 --tabstop=3 \
  --border-label='  Y O R U   /   Files  ' --border-label-pos=3 \
  --prompt='     Find  ›  ' --info=inline-right \
  --separator='─' --bind=ctrl-/:toggle-preview \
  --preview='python3 -I \"\$HOME/.local/lib/yoru/file_picker.py\" preview {2}' \
  --preview-window='right:55%:border-left:noinfo:<44(down:55%:border-top:noinfo)' \
  --color=label:#62f3ce,footer:#9ccfd8,info:#acaac4,separator:#645e80,preview-border:#645e80"
if [[ -r "$HOME/.local/lib/yoru/file_picker.py" &&
      ${FZF_CTRL_T_COMMAND-$yoru_files_command} == "$yoru_files_command" ]]; then
    export FZF_CTRL_T_COMMAND="$yoru_files_command"
    export FZF_CTRL_T_OPTS="$yoru_files_opts --footer='↑↓ Move  Ctrl+/ Preview  Enter Insert  Esc Back'"
fi
export FZF_ALT_C_OPTS="--preview 'eza --tree --level=2 --icons=always --color=always -- {}'"
