pub const PAGE_SIZE: usize = 4;
const MAX_NETWORKS: usize = 32;

#[derive(Clone, Debug, Default)]
pub enum Scan {
    #[default]
    Idle,
    Searching(u32),
    Found(Vec<String>),
    Failed,
}

#[derive(Clone, Debug)]
pub struct Wifi {
    enabled: bool,
    scan: Scan,
    page: usize,
    revision: u32,
}

impl Default for Wifi {
    fn default() -> Self {
        Self {
            enabled: true,
            scan: Scan::Idle,
            page: 0,
            revision: 0,
        }
    }
}

impl Wifi {
    pub fn new(enabled: bool) -> Self {
        Self {
            enabled,
            ..Self::default()
        }
    }

    pub fn enabled(&self) -> bool {
        self.enabled
    }

    pub fn scan(&self) -> &Scan {
        &self.scan
    }

    pub fn revision(&self) -> u32 {
        self.revision
    }

    pub fn request(&self) -> Option<u32> {
        match self.scan {
            Scan::Searching(id) => Some(id),
            _ => None,
        }
    }

    pub fn page(&self) -> (usize, usize, &[String]) {
        let Scan::Found(names) = &self.scan else {
            return (0, 0, &[]);
        };
        let start = self.page * PAGE_SIZE;
        (
            self.page,
            names.len().div_ceil(PAGE_SIZE),
            &names[start..(start + PAGE_SIZE).min(names.len())],
        )
    }

    pub(crate) fn toggle(&mut self) {
        self.enabled = !self.enabled;
        self.leave();
    }

    pub(crate) fn begin_scan(&mut self) {
        if self.enabled && self.request().is_none() {
            self.changed();
            self.scan = Scan::Searching(self.revision);
            self.page = 0;
        }
    }

    pub(crate) fn leave(&mut self) {
        self.scan = Scan::Idle;
        self.page = 0;
        self.changed();
    }

    pub(crate) fn scroll(&mut self, forward: bool) {
        let (page, total, _) = self.page();
        let next = if forward {
            (page + 1).min(total.saturating_sub(1))
        } else {
            page.saturating_sub(1)
        };
        if next != page {
            self.page = next;
            self.changed();
        }
    }

    pub fn complete(&mut self, request: u32, result: Result<Vec<String>, ()>) -> bool {
        if self.request() != Some(request) {
            return false;
        }
        self.scan = match result {
            Ok(names) => {
                let mut unique = Vec::new();
                for name in names {
                    if !name.is_empty() && !unique.contains(&name) {
                        unique.push(name);
                        if unique.len() == MAX_NETWORKS {
                            break;
                        }
                    }
                }
                Scan::Found(unique)
            }
            Err(()) => Scan::Failed,
        };
        self.changed();
        true
    }

    fn changed(&mut self) {
        self.revision = self.revision.wrapping_add(1);
    }
}
