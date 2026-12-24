// Native GUI bootstrap. Build with -ldflags="-H windowsgui".
package main

import (
	"context"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"
	"unsafe"
)

var messageBox = syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW")
var shellExecute = syscall.NewLazyDLL("shell32.dll").NewProc("ShellExecuteW")

func utf16(text string) *uint16 {
	pointer, _ := syscall.UTF16PtrFromString(text)
	return pointer
}

func message(text string, flags uintptr) uintptr {
	result, _, _ := messageBox.Call(0, uintptr(unsafe.Pointer(utf16(text))), uintptr(unsafe.Pointer(utf16("LocalInferenceLab"))), flags)
	return result
}

func pythonWindow() string {
	const check = "import pathlib,sys,tkinter; assert sys.version_info >= (3,11); print(pathlib.Path(sys.executable).with_name('pythonw.exe'))"
	paths := []string{filepath.Join(os.Getenv("SystemRoot"), "py.exe")}
	local := os.Getenv("LocalAppData")
	paths = append(paths, filepath.Join(local, "Programs", "Python", "Launcher", "py.exe"))
	for _, pattern := range []string{
		filepath.Join(local, "Programs", "Python", "Python3*", "python.exe"),
		filepath.Join(local, "Python", "pythoncore-*", "python.exe"),
		filepath.Join(os.Getenv("ProgramFiles"), "Python3*", "python.exe"),
	} {
		matches, _ := filepath.Glob(pattern)
		paths = append(paths, matches...)
	}
	for _, path := range paths {
		if !filepath.IsAbs(path) {
			continue
		}
		if _, err := os.Stat(path); err != nil {
			continue
		}
		args := []string{"-X", "utf8", "-c", check}
		if strings.EqualFold(filepath.Base(path), "py.exe") {
			args = append([]string{"-3"}, args...)
		}
		ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		probe := exec.CommandContext(ctx, path, args...)
		probe.SysProcAttr = &syscall.SysProcAttr{HideWindow: true, CreationFlags: 0x08000000}
		output, err := probe.Output()
		cancel()
		if err != nil {
			continue
		}
		windowed := strings.TrimSpace(string(output))
		if filepath.IsAbs(windowed) {
			if info, err := os.Stat(windowed); err == nil && info.Mode().IsRegular() {
				return windowed
			}
		}
	}
	return ""
}

func main() {
	if len(os.Args) == 2 && os.Args[1] == "--self-test" {
		if messageBox.Find() != nil || shellExecute.Find() != nil {
			os.Exit(1)
		}
		return
	}
	self, err := os.Executable()
	if err != nil {
		message("The launcher location could not be detected. Extract the whole bundle and try again.", 0x10)
		return
	}
	root := filepath.Dir(self)
	bootstrap := filepath.Join(root, "launcher", "windows", "bootstrap.py")
	if _, err := os.Stat(bootstrap); err != nil {
		message("Extract the entire ZIP before opening Launch LocalInferenceLab.exe.", 0x10)
		return
	}
	python := pythonWindow()
	if python == "" {
		if message("Python 3.11 or newer with Tcl/Tk is needed. Open the official Python installer page? After installation, reopen this launcher.", 0x24) == 6 {
			shellExecute.Call(0, uintptr(unsafe.Pointer(utf16("open"))), uintptr(unsafe.Pointer(utf16("https://www.python.org/downloads/windows/"))), 0, 0, 1)
		}
		return
	}
	process := exec.Command(python, bootstrap)
	process.Dir = root
	process.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
	if err := process.Start(); err != nil {
		message("The setup window could not start. Check that Python and Tcl/Tk are installed.", 0x10)
	}
}
