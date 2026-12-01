package org.nsa.hall.transfer

import org.json.JSONObject
import java.io.File
import java.nio.file.Files

/** Caller holds the operation lock, excludes runtimes and resolves SaveSwap first. */
class SaveImportDraft(private val parent: File, private val sync: (File) -> Unit, private val write: (File, JSONObject) -> Unit) {
    private val owner = File(parent, "import-owner.json")
    private fun name(id: String): String { require(id.matches(Regex("[A-Za-z0-9-]{1,160}"))); return "import-$id" }
    fun begin(id: String): File {
        require(!owner.exists() && !File(parent, "import-journal.json").exists())
        val stage = File(parent, name(id)); require(!stage.exists())
        write(owner, JSONObject().put("owner_schema", 1).put("operation_id", id).put("staging", stage.name))
        require(stage.mkdir()); sync(stage); sync(parent)
        return stage
    }
    fun recover() {
        require(!File(parent, "import-journal.json").exists() && !File(parent, "before-import").exists()) { "存档交换尚待恢复，已保留暂存" }
        if (owner.exists()) {
            require(!Files.isSymbolicLink(owner.toPath()) && owner.length() in 1..16384)
            val record = org.nsa.hall.security.strictObject(owner.readBytes())
            require(record.getInt("owner_schema") == 1 && record.getString("staging") == name(record.getString("operation_id")))
            deletePrivateTree(File(parent, record.getString("staging"))); sync(parent)
            require(owner.delete()); sync(parent)
        }
        // Old versions did not register pre-journal ownership. Under the same
        // exclusion, only these uncommitted, strictly named directories qualify.
        parent.listFiles().orEmpty().filter { it.name.matches(Regex("import-[A-Za-z0-9-]{1,160}")) }.forEach {
            require(it.isDirectory && !Files.isSymbolicLink(it.toPath()))
            deletePrivateTree(it); sync(parent)
        }
    }
}
