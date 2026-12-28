#!/bin/bash
# Step 4b. Run BabyLemmatizer 2.2 (CPU) on every input chunk of step 4a that has no output yet.
# Needs: OpenNMT-py 3.2.0 venv (ST_ONMT, default /home/user/onmt), BabyLemmatizer clone with the six pretrained models
# in models/ (ST_BL). Outputs <chunk>_pp.conllu (post-corrected) next to each input; log in WORK/bl/run.log.
BL=${ST_BL:-/home/user/BabyLemmatizer}; WORK=${ST_WORK:-/home/user/st_work}; ONMT=${ST_ONMT:-/home/user/onmt}; DIR=${ST_BL_DIR:-$WORK/bl/in}
source $ONMT/bin/activate; cd $BL; export BL_EXTRA="${BL_EXTRA:--batch_size 256}"
for f in $(ls $DIR/*.conllu | grep -v -E '_(pp|nn|tagged|lemmatized)\.conllu$' | sort); do
  b=${f%.conllu}; [ -s ${b}_pp.conllu ] && continue
  m=$(basename $f | awk -F'__' '{print $2}')
  echo "$(date +%T) start $f ($m)" >> $DIR/run.log
  python babylemmatizer.py --lemmatize=$m --filename=$f --use-cpu > ${b}.log 2>&1 || echo "FAILED $f" >> $DIR/run.log
  echo "$(date +%T) done $f" >> $DIR/run.log
done
echo "$(date +%T) ALL DONE" >> $DIR/run.log
