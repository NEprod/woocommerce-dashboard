on run {input, parameters}
    set requestText to ""
    if input is not missing value then
        if (count of input) > 0 then set requestText to input as text
    end if
    set trustedRoot to ""
    try
        set trustedRoot to do shell script "/usr/bin/defaults read com.tlcdashboard.ProductionOpener TrustedFolder"
    end try
    set setupOnly to (requestText is "" or requestText is "choose-folder")
    if setupOnly or trustedRoot is "" then
        set chosenRoot to POSIX path of (choose folder with prompt "Select the production designs folder shared with Unraid")
        if chosenRoot is "/" then error "Choose a specific designs folder."
        display dialog ("Allow TLC to open production files inside this folder?" & return & chosenRoot) buttons {"Cancel", "Use folder"} default button "Cancel" cancel button "Cancel"
        do shell script "/usr/bin/defaults write com.tlcdashboard.ProductionOpener TrustedFolder -string " & quoted form of chosenRoot
        set trustedRoot to chosenRoot
        if setupOnly then
            set the clipboard to chosenRoot
            display notification "Paste the copied path into Mac production folder and save." with title "TLC production folder"
            return
        end if
    end if

    set checkPath to "root=$1
file=$2
[[ -d $root && -f $file && $file = /* && $file != *[[:cntrl:]]* ]] || exit 1
root=${root:A}
file=${file:A}
[[ $root != / && $file = \"$root/\"* && $file != *[[:cntrl:]]* ]] || exit 1
case ${file:e:l} in
  3mf|lbrn|lbrn2|ai|psd|psb|pdf|svg|dxf|gcode|stl) print -r -- \"$file\" ;;
  *) exit 1 ;;
esac"
    set verifyCommand to "/bin/zsh -fc " & quoted form of checkPath & " tlc " & quoted form of trustedRoot & " " & quoted form of requestText
    try
        set checkedFile to do shell script verifyCommand
    on error
        error "Check that the file exists inside your selected production folder and has a supported extension."
    end try
    display dialog ("Open production file?" & return & checkedFile) buttons {"Cancel", "Open"} default button "Cancel" cancel button "Cancel"
    if (do shell script verifyCommand) is not checkedFile then error "The file changed. Please try again."
    do shell script "/usr/bin/open " & quoted form of checkedFile
end run
