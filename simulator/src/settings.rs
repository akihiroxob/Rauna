use rauna_app::levels::Levels;
use std::io::{self, Write};
use std::path::{Path, PathBuf};

pub fn path() -> Option<PathBuf> {
    Some(PathBuf::from(std::env::var_os("HOME")?).join("Library/Application Support/Rauna/levels"))
}

pub fn load(path: &Path) -> io::Result<Levels> {
    match std::fs::read(path) {
        Ok(bytes) => {
            let pair = bytes.try_into().map_err(|_| {
                io::Error::new(io::ErrorKind::InvalidData, "Invalid Rauna settings file")
            })?;
            Ok(Levels::from_bytes(pair))
        }
        Err(error) if error.kind() == io::ErrorKind::NotFound => Ok(Levels::default()),
        Err(error) => Err(error),
    }
}

pub fn save(path: &Path, levels: Levels) -> io::Result<()> {
    let parent = path.parent().ok_or(io::ErrorKind::InvalidInput)?;
    std::fs::create_dir_all(parent)?;
    let temporary = parent.join(format!("levels.tmp-{}", std::process::id()));
    let result = (|| {
        let mut file = std::fs::File::create(&temporary)?;
        file.write_all(&levels.to_bytes())?;
        file.sync_all()?;
        std::fs::rename(&temporary, path)
    })();
    if result.is_err() {
        let _ = std::fs::remove_file(temporary);
    }
    result
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn preserves_levels_between_instances() {
        let directory =
            std::env::temp_dir().join(format!("rauna-settings-test-{}", std::process::id()));
        let file = directory.join("levels");
        assert_eq!(load(&file).unwrap(), Levels::default());
        let saved = Levels::from_bytes([35, 0]);
        save(&file, saved).unwrap();
        assert_eq!(load(&file).unwrap(), saved);
        std::fs::remove_file(file).unwrap();
        std::fs::remove_dir(directory).unwrap();
    }
}
