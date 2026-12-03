# Jackson 2 → 3 移植ルール (swagger-core 3.0.0ベース)

## パッケージ
- `com.fasterxml.jackson.databind.*` → `tools.jackson.databind.*`
- `com.fasterxml.jackson.core.*` → `tools.jackson.core.*`
- `com.fasterxml.jackson.dataformat.yaml.*` → `tools.jackson.dataformat.yaml.*`
- `com.fasterxml.jackson.datatype.*` → `tools.jackson.datatype.*` (存在するもののみ)
- **`com.fasterxml.jackson.annotation.*` は変えない** (Jackson 3でもこのまま)

## クラス/メソッド名の変更
- `JsonSerializer` → `ValueSerializer`
- `SerializerProvider` → `SerializationContext`
- `JsonDeserializer` → `ValueDeserializer` (要確認: 3.0.0の既存コードを参照)
- `JsonMappingException` → `DatabindException`
- `writeStringField/writeNullField/...Field(...)` → `writeStringProperty/writeNullProperty/...Property(...)`
- `JsonParser` → そのまま? (要確認)
- `ObjectMapper`/`JsonNode` 等は tools.jackson.databind 配下に同名で存在

## 解決の方針
1. 衝突マーカー内: integration(oas32)側の**意味的追加**を採用する。HEAD(3.0.0)側はjackson3化だけのことが多い
2. マーカー外も含めファイル全体を見て、Jackson 2のimport/APIが残っていたら変換する(自動マージ部分に残っていることがある)
3. 迷ったら**3.0.0ブランチ内の既存の移行済みコード**(同じファイルのHEAD側、周辺ファイル)を正解の手本にする
4. swagger-models等のモデルクラスはアノテーションのみなので変更不要なことが多い

## 注意
- `getConstSetFlag`/`getConst`/`get$self` 等はoas32追加のモデルAPI。消さないこと
- compileは全ファイル解決後に一括で行うので、個別ファイルではコンパイルを試みなくてよい
