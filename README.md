# \# All: Oracle 1, Oracle 2 আর তার থেকে তৈরি সব ফাইল

# 

# তারিখ: ৩০ নভেম্বর ২০২৬ · মূল ফাইলগুলোর কপি (মূলগুলো `keel\_01\\data\\`, `results\\`, `release\\`-এ আগের মতোই আছে)।

# ৫টা agent: `20250807\_openhands\_gpt5`, `20250623\_warp`, `20250519\_trae`,

# `20250611\_moatless\_claude-4-sonnet-20250514`, `20251124\_mini-v1.16.0\_claude-opus-4-5-20251101`।

# 

# | Folder | ভেতরে | মূল জায়গা |

# |---|---|---|

# | `1\_oracle1\\verified.jsonl` | SWE-bench Verified-এর ৫০০টা bug (issue, gold patch, test-এর তালিকা) | `results\\verified.jsonl` |

# | `1\_oracle1\\submissions\\<agent>\\` | প্রতিটা agent-এর `results\\results.json` (Oracle 1 label; mini-র নেই), `metadata.yaml`, `logs\\<bug>\\patch.diff` আর `report.json`, `trajs\\` (agent-এর কাজের log) · মোট ১.৩ GB | `data\\submissions\\` |

# | `2\_oracle2\\swe\_abs\_per\_instance\_verdicts.json` | SWE-ABS-এর শক্ত test-এর ফল, ৩৯ agent × ৫০০ (SHA-256 8c9d31cc…650228d) | `data\\sweabs\\` |

# | `2\_oracle2\\per\_agent\\<agent>.json` আর `.csv` | ওই ফাইল থেকে শুধু আমাদের ৫টা agent, আলাদা আলাদা, ৫০০টা record করে | `data\\sweabs\\per\_agent\\` |

# | `3\_records\\<agent>.jsonl` | Keel-এর record: প্রতিটা patch-এর `orig` (Oracle 1) আর `abs` (Oracle 2) label, ১৪টা feature, diff · ৫ × ৫০০ | `results\\agents\\` |

# | `4\_dataset\\` | `patches.jsonl` (২৫০০ row), `agents.csv`, `README.md` (datasheet, CC BY 4.0), `LICENSE`, `fetch\_patches.py` | `release\\silent-failures-v1\\` |

# | `5\_silent\_failure\_results\\` | Silent failure analysis (RQ2)-এর সব CSV, চার্ট, `README.md`, `results.json` | `results\\rq2\\` |

# | `6\_notes\\` | `SOURCES.md` (উৎস, hash, সংখ্যা, অমিল), `fetch.log` (download-এর log), `gap2-analysis-plan.md` | `data\\`, `docs\\` |

# 

# \## সংখ্যা (৫টা agent)

# 

# | Agent | Patch | Orig পাস | Abs পাস | Silent failure | Trajectory |

# |---|---|---|---|---|---|

# | OpenHands-GPT5 | 499 | 359 | 306 | 53 | 500 |

# | Warp | 497 | 355 | 263 | 91 | 497 |

# | TRAE | 500 | 353 | 271 | 82 | 500 |

# | Moatless | 497 | 354 | 281 | 73 | 500 |

# | mini-SWE-agent | 500 | 372 | 290 | 81 | 500 |

# | মোট | 2493 | 1793 | 1411 | 380 | 2497 |

# 

# এই folder শুধু কপি। কিছু আবার বানাতে হলে মূল জায়গার ফাইল আর `keel eval …` command ব্যবহার করো (`6\_notes\\SOURCES.md` দেখো)।



