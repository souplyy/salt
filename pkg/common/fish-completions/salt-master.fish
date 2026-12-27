# salt-master completion for fish shell
# See salt_common.fish in the same folder for the information

# Load the shared helper functions. Fish only autoloads completion files
# matching command names, so salt_common.fish must be sourced explicitly.
set -l salt_completion_dir (dirname (status filename))
source $salt_completion_dir/salt_common.fish
