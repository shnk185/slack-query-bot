for file in ../docs_static/*.txt; do
  curl --fail-with-body \
    --request POST \
    --url http://localhost:8000/api/documents \
    --form "file=@${file}" || break
done